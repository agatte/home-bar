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
    required: float | None
    short: float
    bottles: list[Bottle]
    swap: Ingredient | None = None
    unit: str = "ml"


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
    "pepsi cola": "cola", "coca-cola": "cola",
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
    unlimited = await session.scalars(select(Bottle.ingredient_id).where(
        Bottle.is_active.is_(True), Bottle.stock_unit == "on_hand"))
    return set(unlimited) | {i.id for i in ingredients if i.name.strip().casefold() in names}


class StockIndex(dict[int, list[Bottle]]):
    def __init__(self, staples: set[int]):
        super().__init__((iid, []) for iid in staples)
        self.staples = staples
        self.swaps: dict[int, tuple[Ingredient, float]] = {}
        self.names: dict[int, str] = {}
        self.by_name: dict[str, Ingredient] = {}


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
    index.by_name = by_name
    index.names = {i.id: name for name, i in by_name.items()}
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


def _measure(index, line, count):
    unit = (line.unit or "").lower().strip().rstrip(".")
    name = index.names.get(line.ingredient_id)
    if unit in {"whole", "piece", "pieces", "count", "each"} or (
        not unit and name and ingredient_service.suggested_unit(index.by_name[name]) == "count"
    ):
        return "count", (line.amount or 0) * count or None
    if unit in {"g", "gram", "grams", "kg"}:
        return "g", (line.amount or 0) * count * (1000 if unit == "kg" else 1) or None
    # House estimates for granulated sugar. A teaspoon or a small cube is about 4 g.
    if name == "sugar":
        factor = {"tsp": 4, "tbsp": 12, "cube": 4, "cubes": 4}.get(unit)
        if "cube" in (line.original_text or "").lower():
            factor = 4
        return "g", (line.amount or 0) * (factor or 0) * count or None
    return "ml", (line.amount or 0) * _ML.get(unit, 0) * count or None


def _alternatives(index, line, pour):
    name = index.names.get(line.ingredient_id)
    if line.ingredient_id in index.swaps and pour.unit == "ml":
        yield index.swaps[line.ingredient_id]
    if name == "blended whiskey" and pour.unit == "ml":
        yield index.by_name.get("bourbon"), 1
    if name == "sugar" and pour.unit == "g":
        for syrup, sweetness in SYRUPS.items():
            yield index.by_name.get(syrup), 1.6 / sweetness
    if pour.unit == "count" and "juice of" in (line.original_text or "").lower():
        for fruit, estimate in (("lemon", 30), ("lime", 22.5)):
            if name == fruit:
                yield index.by_name.get(fruit + " juice") or index.by_name.get("fresh " + fruit + " juice"), estimate


def plan_pours(index: StockIndex, lines: list[RecipeIngredient], servings: int | dict[int, int] = 1):
    """Reserve exact requirements first, then try full measured alternatives."""
    remaining: dict[Bottle, float] = {}
    pours: dict[int, Pour] = {}
    pending = []
    required = [ri for ri in lines if not ri.is_optional and not ri.is_garnish]
    for ri in sorted(required, key=lambda r: (len(index.get(r.ingredient_id, [])), r.id)):
        options = index.get(ri.ingredient_id, [])
        count = servings[ri.recipe_id] if isinstance(servings, dict) else servings
        unit, amount = _measure(index, ri, count)
        if not amount or amount <= 0 or (options and not any(b.stock_unit == unit for b in options)):
            amount = None
        pour = Pour(amount, amount or 0, [], unit=unit)
        pours[ri.id] = pour
        if ri.ingredient_id in index.staples:
            pour.short = 0
            continue
        if amount is None:
            pour.bottles = options[:1]
            continue
        alternatives = list(_alternatives(index, ri, pour))
        trial = remaining.copy() if alternatives else remaining
        _reserve(options, pour, trial)
        if alternatives and pour.short:
            pending.append((ri, alternatives))
        else:
            remaining = trial

    for ri, alternatives in pending:
        original = pours[ri.id]
        for other, ratio in alternatives:
            if not other or other.id not in index:
                continue
            amount = original.required * ratio
            candidate = Pour(amount, amount, [], other)
            trial = remaining.copy()
            _reserve(index[other.id], candidate, trial)
            if not candidate.short:
                pours[ri.id], remaining = candidate, trial
                break
        else:
            original.short = original.required
            original.bottles.clear()
            _reserve(index.get(ri.ingredient_id, []), original, remaining)
    return pours, remaining


def _reserve(options, pour, remaining):
    for bottle in options:
        if bottle.stock_unit != pour.unit:
            continue
        balance = bottle.remaining_ml if bottle.stock_unit == "ml" else bottle.quantity
        if balance is None:
            balance = bottle.volume_ml * bottle.current_amount_pct / 100
        available = remaining.get(bottle, balance)
        if available <= 0:
            continue
        used = min(available, pour.short)
        remaining[bottle] = available - used
        pour.bottles.append(bottle)
        pour.short -= used
        if pour.short < 1e-6:
            pour.short = 0
            break
