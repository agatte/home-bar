"""Party mode session management."""
import asyncio
import logging
from collections import Counter
from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.models import AppSetting, Order, PartySession, Recipe

logger = logging.getLogger("home_bar.party")


def _local_time(value: datetime) -> datetime:
    # SQLite returns naive values for our UTC columns.
    try:
        zone = ZoneInfo(settings.TIMEZONE)
    except ZoneInfoNotFoundError:
        zone = timezone.utc
    return value.replace(tzinfo=timezone.utc).astimezone(zone)


# One process. Serialize callbacks with host and guest actions.
lifecycle_lock = asyncio.Lock()
last_calls: dict[int, asyncio.Task] = {}


async def set_last_call(session: AsyncSession, active: bool) -> None:
    await _set_setting(session, "last_call", {"active": active})
    await session.commit()


async def get_current(session: AsyncSession) -> Optional[dict]:
    """Get current party mode state."""
    result = await session.execute(
        select(AppSetting).where(AppSetting.key == "party_mode")
    )
    setting = result.scalars().first()
    if not setting or not setting.value.get("active"):
        return {"active": False, "session": None}

    session_id = setting.value.get("session_id")
    if not session_id:
        return {"active": False, "session": None}

    result = await session.execute(
        select(PartySession).where(PartySession.id == session_id)
    )
    party = result.scalars().first()
    if not party or party.ended_at:
        return {"active": False, "session": None}

    # Get order counts
    order_counts = await _get_order_counts(session, session_id)

    guests = await session.scalar(
        select(func.count(func.distinct(func.lower(func.trim(Order.guest_name)))))
        .where(Order.session_id == session_id, Order.status != "cancelled")
    )

    # Get venmo username and last_call state
    venmo = await _get_setting(session, "venmo_username")
    last_call = await _get_setting_raw(session, "last_call")
    last_call_active = last_call.get("active", False) if last_call else False

    return {
        "active": True,
        "last_call": last_call_active,
        "session": {
            "id": party.id,
            "name": party.name,
            "started_at": _local_time(party.started_at).isoformat(),
            "menu_recipe_ids": party.menu_recipe_ids,
            "order_counts": order_counts,
            "ordering_guests": guests,
        },
        "venmo_username": venmo,
    }


async def activate(
    session: AsyncSession,
    name: Optional[str] = None,
    menu_recipe_ids: Optional[list[int]] = None,
) -> dict:
    """Activate party mode and create a new session."""
    # Check if already active
    current = await get_current(session)
    if current and current.get("active"):
        return current

    party = PartySession(
        name=name or f"Party {_local_time(datetime.now(timezone.utc)).strftime('%b %d')}",
        menu_recipe_ids=menu_recipe_ids,
    )
    session.add(party)
    await session.flush()

    # Set app_settings
    await _set_setting(session, "party_mode", {
        "active": True,
        "session_id": party.id,
    })
    # Clear any stuck last_call flag from a prior party whose fade didn't finish.
    await _set_setting(session, "last_call", {"active": False})

    await session.commit()
    logger.info(f"Party mode activated: session {party.id} ({party.name})")

    # Only HomeHub selects Social and music. Never echo an activation back.
    return await get_current(session)


async def deactivate(session: AsyncSession) -> Optional[dict]:
    """Deactivate party mode, compute stats, and close the session."""
    current = await get_current(session)
    if not current or not current.get("active"):
        return {"active": False, "session": None}

    session_id = current["session"]["id"]

    # Close the session
    result = await session.execute(
        select(PartySession).where(PartySession.id == session_id)
    )
    party = result.scalars().first()
    if party:
        party.ended_at = datetime.now(timezone.utc)

    # A ready drink must not reappear in the next party.
    result = await session.execute(
        select(Order)
        .where(Order.session_id == session_id)
        .where(Order.status.in_(["pending", "making", "ready"]))
    )
    for order in result.scalars().all():
        order.status = "cancelled"

    await session.flush()
    stats = await compute_stats(session, session_id)
    if party:
        party.stats = stats

    # Update app_settings
    await _set_setting(session, "party_mode", {"active": False})
    await _set_setting(session, "last_call", {"active": False})
    await session.commit()

    task = last_calls.pop(session_id, None)
    if task and task is not asyncio.current_task():
        task.cancel()
    logger.info(f"Party mode deactivated: session {session_id}")
    return {"active": False, "session": None, "stats": stats}


async def compute_stats(session: AsyncSession, session_id: int) -> dict:
    """Compute analytics for a party session."""
    result = await session.execute(
        select(Order).where(Order.session_id == session_id)
    )
    orders = result.scalars().all()

    delivered = [o for o in orders if o.status == "delivered"]
    total_orders = len(delivered)
    unique_guests = len({o.guest_name for o in delivered})

    # Most popular recipe
    recipe_counts = Counter(o.recipe_id for o in delivered)
    most_popular_id = recipe_counts.most_common(1)[0][0] if recipe_counts else None
    most_popular_name = None
    if most_popular_id:
        r = await session.execute(
            select(Recipe.name).where(Recipe.id == most_popular_id)
        )
        most_popular_name = r.scalar()

    # Peak hour
    hour_counts = Counter(_local_time(o.created_at).hour for o in delivered if o.created_at)
    peak_hour = hour_counts.most_common(1)[0][0] if hour_counts else None

    return {
        "total_orders": total_orders,
        "unique_guests": unique_guests,
        "most_popular": most_popular_name,
        "most_popular_count": recipe_counts.most_common(1)[0][1] if recipe_counts else 0,
        "peak_hour": peak_hour,
        "total_cancelled": len([o for o in orders if o.status == "cancelled"]),
    }


async def get_history(session: AsyncSession) -> list[dict]:
    """Get past party sessions."""
    result = await session.execute(
        select(PartySession).order_by(PartySession.started_at.desc())
    )
    sessions = result.scalars().all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "started_at": _local_time(s.started_at).isoformat(),
            "ended_at": _local_time(s.ended_at).isoformat() if s.ended_at else None,
            "stats": s.stats,
        }
        for s in sessions
    ]


async def get_party_menu(session: AsyncSession, current: dict | None = None) -> list[dict]:
    """Get recipes available on the current party menu."""
    if current is None:
        current = await get_current(session)
    if not current or not current.get("active"):
        return []

    menu_ids = current["session"].get("menu_recipe_ids")

    query = select(Recipe)
    if menu_ids is not None:
        query = query.where(Recipe.id.in_(menu_ids))
    query = query.order_by(Recipe.name)

    result = await session.execute(query)
    recipes = result.scalars().all()

    return [
        {
            "id": r.id,
            "name": r.name,
            "slug": r.slug,
            "category": r.category,
            "glass_type": r.glass_type,
            "image_url": r.image_url,
            "color_hex": r.color_hex,
        }
        for r in recipes
    ]


async def _get_order_counts(session: AsyncSession, session_id: int) -> dict:
    """Get order count by status for a session."""
    result = await session.execute(
        select(Order.status, func.count())
        .where(Order.session_id == session_id)
        .group_by(Order.status)
    )
    counts = dict(result.all())
    return {
        "pending": counts.get("pending", 0),
        "making": counts.get("making", 0),
        "ready": counts.get("ready", 0),
        "delivered": counts.get("delivered", 0),
        "cancelled": counts.get("cancelled", 0),
    }


async def _get_setting_raw(session: AsyncSession, key: str) -> Optional[dict]:
    """Get raw dict value from app_settings."""
    result = await session.execute(
        select(AppSetting).where(AppSetting.key == key)
    )
    setting = result.scalars().first()
    if setting and isinstance(setting.value, dict):
        return setting.value
    return None


async def _get_setting(session: AsyncSession, key: str) -> Optional[str]:
    """Get a value from app_settings."""
    result = await session.execute(
        select(AppSetting).where(AppSetting.key == key)
    )
    setting = result.scalars().first()
    if setting and isinstance(setting.value, dict):
        return setting.value.get("value")
    return None


async def _set_setting(session: AsyncSession, key: str, value: dict) -> None:
    """Set a value in app_settings."""
    result = await session.execute(
        select(AppSetting).where(AppSetting.key == key)
    )
    existing = result.scalars().first()
    if existing:
        existing.value = value
    else:
        session.add(AppSetting(key=key, value=value))
