"""Inventory / bottle management business logic."""
import logging
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Bottle, Ingredient, RecipeIngredient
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
        bottle.remaining_ml = None
        bottle.current_amount_pct = max(0, min(100, amount_pct))
    elif delta_pct is not None:
        bottle.remaining_ml = None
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


# Only convert units with a defined volume. A "part", fruit or splash is
# presence-only and should never silently subtract an arbitrary percentage.
_OZ = 29.5735295625
_ML = {
    "oz": _OZ, "fl oz": _OZ, "ounce": _OZ, "ounces": _OZ,
    "ml": 1, "cl": 10, "l": 1000, "tsp": _OZ / 6, "tbsp": _OZ / 2,
    "tblsp": _OZ / 2, "shot": 1.5 * _OZ, "jigger": 1.5 * _OZ,
}


@dataclass
class Pour:
    required_ml: float | None
    remaining_ml: float
    bottles: list[Bottle]


async def stock_index(session: AsyncSession) -> dict[int, list[Bottle]]:
    """Exact stock first, then descendants. Never infer ownership from a substring."""
    ingredients = {i.id: i for i in await session.scalars(select(Ingredient))}
    parents = {i.parent_id for i in ingredients.values()}
    bottles = await session.scalars(
        select(Bottle).where(Bottle.is_active.is_(True), Bottle.current_amount_pct > 0)
        .order_by(Bottle.id)
    )
    index: dict[int, list[Bottle]] = {}
    for bottle in bottles:
        node = ingredients.get(bottle.ingredient_id)
        seen = set()
        while node and node.id not in seen:
            seen.add(node.id)
            if node.parent_id is not None or node.id not in parents:
                index.setdefault(node.id, []).append(bottle)
            node = ingredients.get(node.parent_id)
    # Fresh Lemon Juice and Lemon Juice are equivalent, unlike Rum and Rum Cream.
    juices: dict[str, list[Ingredient]] = {}
    for item in ingredients.values():
        name = item.name.casefold().strip()
        if name.endswith(" juice"):
            juices.setdefault(name.removeprefix("fresh "), []).append(item)
    for variants in juices.values():
        matches = {b.id: b for item in variants for b in index.get(item.id, [])}
        if matches:
            for item in variants:
                index[item.id] = list(matches.values())
    for key, options in index.items():
        options.sort(key=lambda b: (b.ingredient_id != key, b.id))
    return index


def plan_pours(index: dict[int, list[Bottle]], lines: list[RecipeIngredient], servings: int | dict[int, int] = 1):
    """Reserve specific requirements first, sharing each bottle's capacity across lines."""
    remaining: dict[Bottle, float] = {}
    pours: dict[int, Pour] = {}
    required = [ri for ri in lines if not ri.is_optional and not ri.is_garnish]
    for ri in sorted(required, key=lambda r: (len(index.get(r.ingredient_id, [])), r.id)):
        options = index.get(ri.ingredient_id, [])
        factor = _ML.get((ri.unit or "").lower().strip().rstrip("."))
        count = servings[ri.recipe_id] if isinstance(servings, dict) else servings
        amount = ri.amount * factor * count if factor and ri.amount and ri.amount > 0 else None
        pour = Pour(amount, amount or 0, [])
        pours[ri.id] = pour
        if amount is None:
            pour.bottles = options[:1]
            continue
        for bottle in options:
            balance = bottle.remaining_ml
            if balance is None:
                balance = bottle.volume_ml * bottle.current_amount_pct / 100
            available = remaining.get(bottle, balance)
            if available <= 0:
                continue
            used = min(available, pour.remaining_ml)
            remaining[bottle] = available - used
            pour.bottles.append(bottle)
            pour.remaining_ml -= used
            if pour.remaining_ml < 1e-6:
                pour.remaining_ml = 0
                break
    return pours, remaining
