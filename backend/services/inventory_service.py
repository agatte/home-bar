"""Inventory / bottle management business logic."""
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Bottle
from backend.services import ingredient_service

logger = logging.getLogger("home_bar.inventory")


async def get_low_stock(session: AsyncSession) -> list[Bottle]:
    """Return active bottles below their low-stock threshold."""
    result = await session.execute(
        select(Bottle)
        .where(Bottle.is_active.is_(True))
        .where(Bottle.current_amount_pct <= Bottle.low_stock_threshold)
        .order_by(Bottle.current_amount_pct)
    )
    return list(result.scalars().all())


async def adjust_stock(
    session: AsyncSession,
    bottle_id: int,
    amount_pct: int | None = None,
    delta_pct: int | None = None,
) -> Bottle | None:
    """Adjust stock level — absolute or delta."""
    result = await session.execute(
        select(Bottle).where(Bottle.id == bottle_id)
    )
    bottle = result.scalars().first()
    if not bottle:
        return None

    if amount_pct is not None:
        bottle.current_amount_pct = max(0, min(100, amount_pct))
    elif delta_pct is not None:
        new_val = bottle.current_amount_pct + delta_pct
        bottle.current_amount_pct = max(0, min(100, new_val))

    await session.commit()
    await session.refresh(bottle)
    return bottle


async def get_bottles_for_ingredient(
    session: AsyncSession, ingredient_id: int
) -> list[Bottle]:
    """Get active bottles matching an ingredient or any of its descendants."""
    child_ids = await ingredient_service.get_children_ids(session, ingredient_id)
    result = await session.execute(
        select(Bottle)
        .where(Bottle.is_active.is_(True))
        .where(Bottle.ingredient_id.in_(child_ids))
    )
    return list(result.scalars().all())
