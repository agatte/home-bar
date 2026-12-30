"""Inventory / bottle management business logic."""
import logging
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import AppSetting, Bottle, Ingredient, RecipeIngredient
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
    staples = await staple_ids(session)
    return [b for b in result.scalars() if b.ingredient_id not in staples]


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
    swap: Ingredient | None = None


DEFAULT_STAPLES = {
    "water", "plain water", "cold water", "hot water", "tap water", "chilled water",
    "boiling water", "warm water", "ice", "ice cubes", "ice cube", "crushed ice",
    "cubed ice", "ice water", "filtered water",
}
PANTRY = {"sugar", "brown sugar", "salt", "honey"}
# Approximate equal sweetness by volume for 1:1 and 2:1 sugar syrups.
SYRUPS = {"simple syrup": 1, "rich simple syrup": 1.3562}
ALIASES = {
    "bourbon whiskey": "bourbon", "bourbon whisky": "bourbon", "whisky": "whiskey",
    "angostura aromatic bitters": "angostura bitters", "white rum": "light rum",
    "club soda": "soda water", "carbonated water": "soda water",
}
BRANDS = {
    "maker's mark": "bourbon", "bulleit bourbon": "bourbon",
    "tito's vodka": "vodka", "absolut vodka": "vodka",
}


def recipe_label(recipe, name):
    # Older imports mapped even plain water to Hot Water.
    if name == "Hot Water" and "cold water" in recipe.instructions.casefold():
        return "Cold Water"
    if name == "Hot Water" and recipe.slug == "mint-lemonade":
        return "Water"
    return name


async def staple_ids(session, ingredients=None) -> set[int]:
    if ingredients is None:
        ingredients = await session.scalars(select(Ingredient))
    setting = await session.get(AppSetting, "pantry")
    names = DEFAULT_STAPLES | (PANTRY.intersection(setting.value["names"]) if setting else set())
    return {i.id for i in ingredients if i.name.strip().casefold() in names}


class StockIndex(dict[int, list[Bottle]]):
    def __init__(self, staples: set[int]):
        super().__init__((iid, []) for iid in staples)
        self.staples = staples
        self.swaps: dict[int, tuple[Ingredient, float]] = {}


async def stock_index(session: AsyncSession) -> StockIndex:
    """Exact stock first, then descendants. Never infer ownership from a substring."""
    ingredients = {i.id: i for i in await session.scalars(select(Ingredient))}
    parents = {i.parent_id for i in ingredients.values()}
    bottles = await session.scalars(
        select(Bottle).where(Bottle.is_active.is_(True), Bottle.current_amount_pct > 0)
        .order_by(Bottle.id)
    )
    index = StockIndex(await staple_ids(session, ingredients.values()))
    by_name = {i.name.strip().casefold(): i for i in ingredients.values()}
    for name, strength in SYRUPS.items():
        other = next(k for k in SYRUPS if k != name)
        if name in by_name and other in by_name:
            index.swaps[by_name[name].id] = (by_name[other], strength / SYRUPS[other])
    branded: dict[str, list[Bottle]] = {}
    for bottle in bottles:
        node = ingredients.get(bottle.ingredient_id)
        if bottle.ingredient_id in index.staples:
            continue
        if node and (generic := BRANDS.get(node.name.strip().casefold())):
            branded.setdefault(generic, []).append(bottle)
        seen = set()
        while node and node.id not in seen:
            seen.add(node.id)
            if node.id not in index.staples and (node.parent_id is not None or node.id not in parents):
                index.setdefault(node.id, []).append(bottle)
            node = ingredients.get(node.parent_id)
    # Fresh Lemon Juice and Lemon Juice are equivalent, unlike Rum and Rum Cream.
    groups: dict[str, list[Ingredient]] = {}
    for item in ingredients.values():
        name = item.name.casefold().strip()
        key = name.removeprefix("fresh ") if name.endswith(" juice") else ALIASES.get(name, name)
        groups.setdefault(key, []).append(item)
    for key, variants in groups.items():
        matches = {b.id: b for item in variants for b in index.get(item.id, [])}
        matches.update({b.id: b for b in branded.get(key, [])})
        if matches:
            for item in variants:
                index[item.id] = list(matches.values())
    for key, options in index.items():
        options.sort(key=lambda b: (b.ingredient_id != key, b.id))
    return index


def plan_pours(index: StockIndex, lines: list[RecipeIngredient], servings: int | dict[int, int] = 1):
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
        if ri.ingredient_id in index.staples:
            pour.remaining_ml = 0
            continue
        if amount is None:
            pour.bottles = options[:1]
            continue
        if ri.ingredient_id in index.swaps:
            trial = remaining.copy()
            _reserve(options, pour, trial)
            if pour.remaining_ml:
                # Leave the partial balance untouched until we know if a full swap fits.
                pours[ri.id] = Pour(amount, amount, [])
            else:
                remaining = trial
        else:
            _reserve(options, pour, remaining)

    # Protect exact requirements first. Only use a swap for a full measured pour.
    for ri in required:
        pour = pours[ri.id]
        if not pour.remaining_ml or ri.ingredient_id not in index.swaps:
            continue
        other, ratio = index.swaps[ri.ingredient_id]
        amount = pour.required_ml * ratio
        candidate = Pour(amount, amount, [], other)
        trial = remaining.copy()
        _reserve(index.get(other.id, []), candidate, trial)
        if not candidate.remaining_ml:
            pours[ri.id], remaining = candidate, trial
        else:
            _reserve(index.get(ri.ingredient_id, []), pour, remaining)
    return pours, remaining


def _reserve(options, pour, remaining):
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
