"""Party mode endpoints."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas.party import PartyActivate, VenmoUpdate
from backend.database import get_session
from backend.models import AppSetting
from backend.services import party_service

router = APIRouter(prefix="/api/party", tags=["party"])


@router.get("")
async def get_party_state(session: AsyncSession = Depends(get_session)) -> dict:
    """Get current party mode state."""
    return await party_service.get_current(session)


@router.post("/activate")
async def activate_party(
    body: PartyActivate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Enter party mode and create a new session."""
    return await party_service.activate(
        session, name=body.name, menu_recipe_ids=body.menu_recipe_ids
    )


@router.post("/deactivate")
async def deactivate_party(session: AsyncSession = Depends(get_session)) -> dict:
    """Exit party mode, close session, compute stats."""
    return await party_service.deactivate(session)


@router.get("/history")
async def get_history(session: AsyncSession = Depends(get_session)) -> dict:
    """Get past party sessions with stats."""
    sessions = await party_service.get_history(session)
    return {"sessions": sessions, "count": len(sessions)}


@router.get("/stats")
async def get_live_stats(session: AsyncSession = Depends(get_session)) -> dict:
    """Get live analytics for current party session."""
    current = await party_service.get_current(session)
    if not current or not current.get("active"):
        raise HTTPException(status_code=404, detail="No active party")

    session_id = current["session"]["id"]
    stats = await party_service.compute_stats(session, session_id)
    stats["order_counts"] = current["session"]["order_counts"]
    return stats


@router.get("/menu")
async def get_party_menu(session: AsyncSession = Depends(get_session)) -> dict:
    """Get recipes available on the current party menu."""
    recipes = await party_service.get_party_menu(session)
    return {"recipes": recipes, "count": len(recipes)}


@router.put("/venmo")
async def update_venmo(
    body: VenmoUpdate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Update Venmo username for tip jar."""
    from sqlalchemy import select
    result = await session.execute(
        select(AppSetting).where(AppSetting.key == "venmo_username")
    )
    existing = result.scalars().first()
    if existing:
        existing.value = {"value": body.username.strip()}
    else:
        session.add(AppSetting(
            key="venmo_username",
            value={"value": body.username.strip()},
        ))
    await session.commit()
    return {"status": "ok", "username": body.username.strip()}
