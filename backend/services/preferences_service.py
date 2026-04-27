"""User preferences — persistent per-app settings stored in app_settings."""
import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import AppSetting, Ingredient

logger = logging.getLogger("home_bar.preferences")

IGNORED_KEY = "ignored_ingredient_ids"


async def get_ignored_ingredient_ids(session: AsyncSession) -> set[int]:
    """Load the set of ingredient IDs the user has marked 'ignore for me'."""
    setting = await session.get(AppSetting, IGNORED_KEY)
    if not setting or not isinstance(setting.value, dict):
        return set()
    ids = setting.value.get("ids", [])
    if not isinstance(ids, list):
        return set()
    return {int(x) for x in ids if isinstance(x, (int, float))}


async def _save_ignored(session: AsyncSession, ids: set[int]) -> None:
    setting = await session.get(AppSetting, IGNORED_KEY)
    payload = {"ids": sorted(ids)}
    if setting:
        setting.value = payload
    else:
        session.add(AppSetting(key=IGNORED_KEY, value=payload))
    await session.commit()


async def add_ignored(session: AsyncSession, ingredient_id: int) -> set[int]:
    """Add an ingredient to the ignore list. Idempotent."""
    ids = await get_ignored_ingredient_ids(session)
    ids.add(ingredient_id)
    await _save_ignored(session, ids)
    return ids


async def remove_ignored(session: AsyncSession, ingredient_id: int) -> set[int]:
    """Remove an ingredient from the ignore list. Idempotent."""
    ids = await get_ignored_ingredient_ids(session)
    ids.discard(ingredient_id)
    await _save_ignored(session, ids)
    return ids


async def get_ignored_with_details(session: AsyncSession) -> list[dict]:
    """Return ignored ingredients with full ingredient detail."""
    ids = await get_ignored_ingredient_ids(session)
    if not ids:
        return []
    result = await session.execute(
        select(Ingredient).where(Ingredient.id.in_(ids)).order_by(Ingredient.name)
    )
    return [
        {
            "id": ing.id,
            "name": ing.name,
            "category": ing.category,
            "parent_id": ing.parent_id,
        }
        for ing in result.scalars().all()
    ]


async def ingredient_exists(session: AsyncSession, ingredient_id: int) -> Optional[Ingredient]:
    """Helper: return the Ingredient row or None."""
    return await session.get(Ingredient, ingredient_id)
