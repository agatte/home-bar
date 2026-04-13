"""Health check and status endpoints."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.database import get_session
from backend.models import Bottle, Recipe
from backend.services import party_service, suggestion_engine

router = APIRouter()


@router.get("/health")
async def health_check(request: Request) -> dict:
    """Return service status."""
    return {
        "status": "healthy",
        "service": "Home Bar",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "local_ip": settings.LOCAL_IP,
    }


@router.get("/api/status")
async def get_status(session: AsyncSession = Depends(get_session)) -> dict:
    """Status endpoint for Home Hub integration.

    Returns inventory summary, party state, and a cocktail suggestion.
    Home Hub polls this every ~10 minutes.
    """
    # Bottle counts
    total_bottles_result = await session.execute(
        select(func.count()).where(Bottle.is_active.is_(True))
    )
    total_bottles = total_bottles_result.scalar() or 0

    low_stock_result = await session.execute(
        select(func.count())
        .where(Bottle.is_active.is_(True))
        .where(Bottle.current_amount_pct <= Bottle.low_stock_threshold)
    )
    low_stock_count = low_stock_result.scalar() or 0

    # Recipe count
    total_recipes_result = await session.execute(select(func.count()).select_from(Recipe))
    total_recipes = total_recipes_result.scalar() or 0

    # Makeable count (exact matches)
    try:
        suggestions = await suggestion_engine.get_suggestions(session, max_missing=0)
        makeable_count = len(suggestions)
    except Exception:
        makeable_count = 0

    # Random suggestion
    cocktail_suggestion = None
    try:
        random_pick = await suggestion_engine.get_random_makeable(session)
        if random_pick:
            cocktail_suggestion = {
                "name": random_pick["recipe"]["name"],
                "slug": random_pick["recipe"]["slug"],
                "image_url": random_pick["recipe"].get("image_url"),
            }
    except Exception:
        pass

    # Party state
    party = await party_service.get_current(session)
    party_active = party.get("active", False) if party else False
    session_name = None
    pending_orders = 0
    if party_active and party.get("session"):
        session_name = party["session"].get("name")
        counts = party["session"].get("order_counts", {})
        pending_orders = counts.get("pending", 0) + counts.get("making", 0)

    return {
        "status": "ok",
        "bar_summary": {
            "total_bottles": total_bottles,
            "low_stock_count": low_stock_count,
            "total_recipes": total_recipes,
            "makeable_count": makeable_count,
            "party_mode": party_active,
            "pending_orders": pending_orders,
            "session_name": session_name,
            "cocktail_suggestion": cocktail_suggestion,
        },
    }
