"""Health check and status endpoints."""
import logging
import random
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.config import settings
from backend.database import get_session
from backend.models import Bottle, Recipe
from backend.services import inventory_service, party_service, suggestion_engine

router = APIRouter()


@router.get("/health")
async def health_check(request: Request) -> dict:
    """Return service status."""
    return {
        "status": "healthy",
        "service": "Home Bar",
        "install_url": getattr(request.app.state, "install_url", None),
        "home_hub_available": bool(settings.HOME_HUB_URL),
        "controls_configured": bool(settings.HOME_HUB_URL and settings.HOME_HUB_API_KEY),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "local_ip": request.url.hostname if request.url.hostname not in {
            None, "localhost", "127.0.0.1", "::1", "0.0.0.0"
        } else settings.LOCAL_IP,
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
        .where(Bottle.ingredient_id.not_in(await inventory_service.staple_ids(session)))
    )
    low_stock_count = low_stock_result.scalar() or 0

    # Recipe count
    total_recipes_result = await session.execute(select(func.count()).select_from(Recipe))
    total_recipes = total_recipes_result.scalar() or 0

    # Both HomeHub cards should reflect the same inventory calculation.
    cocktail_suggestion = None
    try:
        suggestions = await suggestion_engine.get_suggestions(session, max_missing=0)
        suggestions = [s for s in suggestions if s.get("availability", "ready") == "ready"]
        makeable_count = len(suggestions)
        if suggestions:
            pick = random.choice(suggestions)["recipe"]
            cocktail_suggestion = {key: pick.get(key) for key in ("name", "slug", "image_url")}
    except Exception:
        logging.getLogger(__name__).exception("Bar recommendation unavailable")
        makeable_count = None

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
            "party_planning": True,
            "total_bottles": total_bottles,
            "low_stock_count": low_stock_count,
            "total_recipes": total_recipes,
            "makeable_count": makeable_count,
            "party_mode": party_active,
            "pending_orders": pending_orders,
            "session_name": session_name,
            "cocktail_suggestion": cocktail_suggestion,
            "suggested": cocktail_suggestion,  # HomeHub guest card
        },
    }
