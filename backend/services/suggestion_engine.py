"""Suggestion engine — 'What Can I Make?' with inventory matching."""
import logging
import random
from datetime import date
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.models import (
    AppSetting,
    Ingredient,
    IngredientSubstitution,
    Recipe,
    RecipeIngredient,
)
from backend.services import flavors, inventory_service, preferences_service

COCKTAIL_OF_DAY_KEY = "cocktail_of_the_day"

# Ingredients used by ≤ this many recipes are auto-treated as effectively-optional
# in match scoring. Default 2 of 446 recipes ≈ 0.5% — captures the long tail of
# obscure imports (Asafoetida, Caramel coloring) while leaving genuinely useful
# rarities (Lillet Blanc, Chartreuse) untouched once they're used by 3+ recipes.
RARE_THRESHOLD = 2

logger = logging.getLogger("home_bar.suggestions")


async def _load_all_ingredients(session: AsyncSession) -> dict[int, Ingredient]:
    """Load all ingredients into a dict keyed by ID."""
    result = await session.execute(select(Ingredient))
    return {i.id: i for i in result.scalars().all()}


async def build_inventory_ingredient_set(session: AsyncSession) -> set[int]:
    """Return IDs with direct stock, descendants or equivalent juice names."""
    return set(await inventory_service.stock_index(session))


async def get_ingredient_usage(session: AsyncSession) -> dict[int, int]:
    """Return {ingredient_id: distinct_recipe_count} for all referenced ingredients."""
    result = await session.execute(
        select(
            RecipeIngredient.ingredient_id,
            func.count(func.distinct(RecipeIngredient.recipe_id)),
        ).group_by(RecipeIngredient.ingredient_id)
    )
    return {row[0]: row[1] for row in result.all()}


def _resolve_ingredient_status(
    ingredient_id: int,
    *,
    stock: inventory_service.StockIndex,
    pour: inventory_service.Pour,
    sub_map: dict[int, list[dict]],
    all_ings: dict[int, Ingredient],
    usage_map: dict[int, int],
    ignored_ids: set[int],
    rare_threshold: int = RARE_THRESHOLD,
) -> tuple[str, Optional[str], Optional[str]]:
    """Resolve a single recipe ingredient's status against inventory + rules.

    Returns (status, substitute_name, substitute_notes).
    Status precedence: have → substitute (parent-class) → substitute (table)
                     → ignored → rare → missing.
    """
    if pour.swap:
        return ("substitute", pour.swap.name, f"Use ≈ {pour.required_ml:.1f} ml for similar sweetness.")
    if ingredient_id in stock:
        if pour.remaining_ml:
            return ("missing", None, None)
        return ("have", None, None)

    # Only an actual generic bottle is a parent substitution. A sibling bottle
    # may satisfy the parent recipe but does not stand in for another child.
    current = all_ings.get(ingredient_id)
    while current and current.parent_id:
        if any(b.ingredient_id == current.parent_id for b in stock.get(current.parent_id, [])):
            return ("substitute", all_ings[current.parent_id].name, "Check the style before using it.")
        current = all_ings.get(current.parent_id)

    for entry in sub_map.get(ingredient_id, []):
        if ingredient_id in stock.swaps and stock.swaps[ingredient_id][0].id == entry["substitute_id"]:
            # Avoid stale half/double notes for unverified syrup pours.
            continue
        if entry["substitute_id"] in stock:
            return ("substitute", entry["name"], entry.get("notes"))

    # 4. User-ignored — treat as effectively optional, but tag for UI
    if ingredient_id in ignored_ids:
        return ("ignored", None, None)

    # 5. Rare — used by ≤ rare_threshold recipes, treat as effectively optional
    if usage_map.get(ingredient_id, 0) <= rare_threshold:
        return ("rare", None, None)

    return ("missing", None, None)


async def build_substitution_map(
    session: AsyncSession,
) -> dict[int, list[dict]]:
    """Build a bidirectional substitution map.

    Returns dict[ingredient_id -> list of {substitute_id, name, notes}].
    Both directions: if A substitutes B, then A->B and B->A are both in the map.
    """
    result = await session.execute(
        select(IngredientSubstitution)
    )
    subs = result.scalars().all()

    all_ings = await _load_all_ingredients(session)
    sub_map: dict[int, list[dict]] = {}

    for sub in subs:
        # Forward: ingredient -> substitute
        sub_map.setdefault(sub.ingredient_id, []).append({
            "substitute_id": sub.substitute_id,
            "name": all_ings[sub.substitute_id].name if sub.substitute_id in all_ings else "Unknown",
            "notes": sub.notes,
        })
        # Reverse: substitute -> ingredient
        sub_map.setdefault(sub.substitute_id, []).append({
            "substitute_id": sub.ingredient_id,
            "name": all_ings[sub.ingredient_id].name if sub.ingredient_id in all_ings else "Unknown",
            "notes": sub.notes,
        })

    return sub_map


def manual_quantity(pour):
    return pour.required_ml is None and bool(pour.bottles)


def line_check(name, status, pour, substitute, notes):
    if pour.swap:
        return "swap", f"{name} → {substitute}. {notes}"
    if status == "substitute":
        return "review", f"Check {substitute} for {name} before pouring."
    if status != "have":
        if pour.bottles and pour.remaining_ml:
            return "missing", f"{name} short by ≈ {pour.remaining_ml:.1f} ml"
        return "missing", f"{name} not stocked"
    if manual_quantity(pour):
        return "review", f"Check quantity of {name}"
    return "ready", ""


async def get_makeable_recipe_ids(
    session: AsyncSession,
    max_missing: int = 0,
    rare_threshold: int = RARE_THRESHOLD,
    *,
    strict: bool = False,
) -> set[int]:
    """Return IDs of recipes makeable with current inventory.

    Lightweight version of get_suggestions() — skips detailed breakdown,
    just counts missing ingredients and returns qualifying recipe IDs.
    """
    stock = await inventory_service.stock_index(session)
    sub_map = await build_substitution_map(session)
    all_ings = await _load_all_ingredients(session)
    usage_map = await get_ingredient_usage(session)
    ignored_ids = await preferences_service.get_ignored_ingredient_ids(session)

    result = await session.execute(
        select(Recipe).options(selectinload(Recipe.ingredients))
    )
    recipes = result.scalars().all()

    makeable_ids: set[int] = set()

    for recipe in recipes:
        pours, _ = inventory_service.plan_pours(stock, recipe.ingredients)
        required = [
            ri for ri in recipe.ingredients
            if not ri.is_optional and not ri.is_garnish
        ]
        if not required:
            continue

        truly_missing = 0
        for ri in required:
            if truly_missing > max_missing:
                break  # Early exit — already over threshold

            status, _, _ = _resolve_ingredient_status(
                ri.ingredient_id,
                stock=stock, pour=pours[ri.id],
                sub_map=sub_map,
                all_ings=all_ings,
                usage_map=usage_map,
                ignored_ids=ignored_ids,
                rare_threshold=rare_threshold,
            )
            if status == "missing" or (strict and (status != "have" or manual_quantity(pours[ri.id]))):
                truly_missing += 1

        if truly_missing <= max_missing:
            makeable_ids.add(recipe.id)

    return makeable_ids


async def get_suggestions(
    session: AsyncSession,
    max_missing: int | None = 0,
    rare_threshold: int = RARE_THRESHOLD,
) -> list[dict]:
    """Get recipes ranked by how makeable they are with current inventory.

    Args:
        max_missing: Maximum number of truly-missing ingredients (0 = exact match only).
            'rare' and 'ignored' ingredients are treated as effectively-optional and
            don't count toward this number.
        rare_threshold: Ingredients used by ≤ this number of recipes are auto-skipped.

    Returns list of dicts with recipe info + ingredient availability breakdown.
    """
    stock = await inventory_service.stock_index(session)
    sub_map = await build_substitution_map(session)
    all_ings = await _load_all_ingredients(session)
    usage_map = await get_ingredient_usage(session)
    ignored_ids = await preferences_service.get_ignored_ingredient_ids(session)

    # Load all recipes with their ingredients in one query
    result = await session.execute(
        select(Recipe).options(selectinload(Recipe.ingredients))
    )
    recipes = result.scalars().all()

    def taste(recipe):
        return flavors.profile(
            all_ings[i.ingredient_id].name for i in recipe.ingredients
            if not i.is_optional and not i.is_garnish and i.ingredient_id in all_ings
        )

    favorite_tags = {tag for recipe in recipes if recipe.is_favorite for tag in taste(recipe)}
    suggestions = []

    for recipe in recipes:
        pours, _ = inventory_service.plan_pours(stock, recipe.ingredients)
        # Only consider required, non-garnish ingredients
        required = [
            ri for ri in recipe.ingredients
            if not ri.is_optional and not ri.is_garnish
        ]
        if not required:
            continue

        checks = []
        matched = 0
        truly_missing_count = 0
        rare_required_count = 0
        missing: list[dict] = []
        total_required = 0

        for ri in required:
            ing_id = ri.ingredient_id
            status, sub_name, sub_notes = _resolve_ingredient_status(
                ing_id,
                stock=stock, pour=pours[ri.id],
                sub_map=sub_map,
                all_ings=all_ings,
                usage_map=usage_map,
                ignored_ids=ignored_ids,
                rare_threshold=rare_threshold,
            )

            checks.append(line_check(all_ings[ing_id].name, status, pours[ri.id], sub_name, sub_notes))
            # 'rare' and 'ignored' are effectively optional — skip them from the
            # required count so they don't drag the recipe toward "unmakeable",
            # but track rare for down-rank scoring.
            if status == "ignored":
                continue
            if status == "rare":
                rare_required_count += 1
                continue

            total_required += 1
            ing_name = all_ings[ing_id].name if ing_id in all_ings else "Unknown"

            if status == "have":
                matched += 1
            elif status == "substitute":
                matched += 1
                missing.append({
                    "ingredient_id": ing_id,
                    "ingredient_name": ing_name,
                    "has_substitute": True,
                    "substitute_name": sub_name,
                    "substitute_notes": sub_notes,
                })
            else:  # "missing"
                truly_missing_count += 1
                missing.append({
                    "ingredient_id": ing_id,
                    "ingredient_name": ing_name,
                    "has_substitute": False,
                    "substitute_name": None,
                    "substitute_notes": None,
                })

        if max_missing is not None and truly_missing_count > max_missing:
            continue

        tags = taste(recipe)
        rank = ("ready", "swap", "review", "missing")
        availability = max((kind for kind, _ in checks), key=rank.index)
        suggestions.append({
            "availability": availability,
            "reasons": [reason for _, reason in checks if reason],
            "recipe": {**_recipe_summary(recipe), "flavors": tags},
            "shared_flavors": [tag for tag in tags if tag in favorite_tags],
            "ingredient_names": [
                inventory_service.recipe_label(recipe, all_ings[ri.ingredient_id].name) for ri in recipe.ingredients
                if ri.ingredient_id in all_ings
            ],
            "ignored_required_count": len(required) - total_required - rare_required_count,
            "matched_count": matched,
            "total_required": total_required,
            "missing_ingredients": missing,
            "truly_missing_count": truly_missing_count,
            "rare_required_count": rare_required_count,
        })

    # Never promote a preferred drink ahead of a fully stocked one.
    suggestions.sort(key=lambda s: (
        s["availability"] != "ready",
        s["truly_missing_count"],
        s["rare_required_count"] + s["ignored_required_count"] + len(s["missing_ingredients"]),
        not s["recipe"]["is_favorite"],
        -len(s["shared_flavors"]),
        s["recipe"]["times_made"] or 0,
        s["recipe"]["name"],
    ))
    return suggestions


async def get_random_makeable(session: AsyncSession) -> Optional[dict]:
    """Return a random fully-makeable recipe suggestion."""
    suggestions = await get_suggestions(session, max_missing=0)
    if not suggestions:
        return None
    return random.choice(suggestions)


async def get_cocktail_of_the_day(session: AsyncSession) -> Optional[dict]:
    """Return today's featured cocktail, recomputing if the saved pick is stale.

    Prefers fully-makeable recipes weighted toward ones made less recently
    (lower times_made). Falls back to any random recipe if inventory is empty.
    Persisted in app_settings keyed by ISO date.
    """
    today_iso = date.today().isoformat()

    # Look up today's saved pick
    stored = await session.get(AppSetting, COCKTAIL_OF_DAY_KEY)
    if stored and isinstance(stored.value, dict) and stored.value.get("date") == today_iso:
        recipe_id = stored.value.get("recipe_id")
        if recipe_id:
            result = await session.execute(
                select(Recipe).options(selectinload(Recipe.ingredients))
                .where(Recipe.id == recipe_id)
            )
            recipe = result.scalars().first()
            if recipe:
                return _recipe_summary(recipe)

    # Pick a new one — weight makeable recipes by inverse times_made
    makeable_ids = await get_makeable_recipe_ids(session, max_missing=0)
    if makeable_ids:
        result = await session.execute(
            select(Recipe).options(selectinload(Recipe.ingredients))
            .where(Recipe.id.in_(makeable_ids))
        )
        candidates = result.scalars().all()
    else:
        # No makeable cocktails — fall back to any recipe so the widget still shows something
        result = await session.execute(
            select(Recipe).options(selectinload(Recipe.ingredients))
        )
        candidates = result.scalars().all()

    if not candidates:
        return None

    # Weight: never-made = highest; decays as times_made grows. Always > 0.
    weights = [1.0 / (1 + (r.times_made or 0)) for r in candidates]
    pick = random.choices(candidates, weights=weights, k=1)[0]

    # Persist
    if stored:
        stored.value = {"date": today_iso, "recipe_id": pick.id}
    else:
        session.add(AppSetting(
            key=COCKTAIL_OF_DAY_KEY,
            value={"date": today_iso, "recipe_id": pick.id},
        ))
    await session.commit()

    return _recipe_summary(pick)


async def get_shopping_list(
    session: AsyncSession,
    rare_threshold: int = RARE_THRESHOLD,
) -> list[dict]:
    """Return ingredients ranked by how many recipes they'd unlock if purchased.

    Only counts recipes whose only truly-missing ingredient is the one in question
    — rare and ignored ingredients are effectively-have for this calculation, so
    we don't recommend buying things you'd auto-skip anyway.
    """
    stock = await inventory_service.stock_index(session)
    sub_map = await build_substitution_map(session)
    all_ings = await _load_all_ingredients(session)
    usage_map = await get_ingredient_usage(session)
    ignored_ids = await preferences_service.get_ignored_ingredient_ids(session)

    result = await session.execute(
        select(Recipe).options(selectinload(Recipe.ingredients))
    )
    recipes = result.scalars().all()

    unlock_map: dict[int, list[str]] = {}

    for recipe in recipes:
        pours, _ = inventory_service.plan_pours(stock, recipe.ingredients)
        required = [
            ri for ri in recipe.ingredients
            if not ri.is_optional and not ri.is_garnish
        ]

        missing_ids: list[int] = []
        for ri in required:
            status, _, _ = _resolve_ingredient_status(
                ri.ingredient_id,
                stock=stock, pour=pours[ri.id],
                sub_map=sub_map,
                all_ings=all_ings,
                usage_map=usage_map,
                ignored_ids=ignored_ids,
                rare_threshold=rare_threshold,
            )
            if status == "missing":
                missing_ids.append(ri.ingredient_id)

        # Only count recipes that are 1 truly-missing ingredient away from makeable
        if len(missing_ids) == 1:
            unlock_map.setdefault(missing_ids[0], []).append(recipe.name)

    items = []
    for ing_id, recipe_names in unlock_map.items():
        ing = all_ings.get(ing_id)
        items.append({
            "ingredient_id": ing_id,
            "ingredient_name": ing.name if ing else "Unknown",
            "ingredient_category": ing.category if ing else "other",
            "unlocks_count": len(recipe_names),
            "unlocked_recipes": sorted(recipe_names),
        })

    items.sort(key=lambda x: -x["unlocks_count"])
    return items


async def get_recipe_availability(
    session: AsyncSession,
    recipe_id: int,
    rare_threshold: int = RARE_THRESHOLD,
    servings: int = 1,
) -> Optional[dict]:
    """Check ingredient availability for a single recipe against current inventory.

    Status values: 'have' | 'substitute' | 'rare' | 'ignored' | 'missing' | 'optional'.
    'rare' and 'ignored' are treated as effectively-optional for makeability totals
    but kept in the ingredients list so the UI can render appropriate hints.
    """
    stock = await inventory_service.stock_index(session)
    sub_map = await build_substitution_map(session)
    all_ings = await _load_all_ingredients(session)
    usage_map = await get_ingredient_usage(session)
    ignored_ids = await preferences_service.get_ignored_ingredient_ids(session)

    result = await session.execute(
        select(Recipe).options(selectinload(Recipe.ingredients))
        .where(Recipe.id == recipe_id)
    )
    recipe = result.scalars().first()
    if not recipe:
        return None

    pours, _ = inventory_service.plan_pours(stock, recipe.ingredients, servings)
    ingredients_status = []
    for ri in (recipe.ingredients or []):
        ing_id = ri.ingredient_id
        ing_name = all_ings[ing_id].name if ing_id in all_ings else "Unknown"

        ing_name = inventory_service.recipe_label(recipe, ing_name)
        if ri.is_garnish or ri.is_optional:
            ingredients_status.append({
                "ingredient_id": ing_id,
                "ingredient_name": ing_name,
                "staple": ing_id in stock.staples,
                "line_id": ri.id,
                "in_stock": ing_id in stock,
                "status": "optional",
                "substitute_name": None,
                "substitute_notes": None,
                "is_garnish": ri.is_garnish,
                "is_optional": ri.is_optional,
            })
            continue

        status, sub_name, sub_notes = _resolve_ingredient_status(
            ing_id,
            stock=stock, pour=pours[ri.id],
            sub_map=sub_map,
            all_ings=all_ings,
            usage_map=usage_map,
            ignored_ids=ignored_ids,
            rare_threshold=rare_threshold,
        )
        ingredients_status.append({
            "ingredient_id": ing_id,
            "ingredient_name": ing_name,
            "line_id": ri.id,
            "in_stock": ing_id in stock,
            "staple": ing_id in stock.staples,
            "adjusted": bool(pours[ri.id].swap),
            "bottles": [{"id": b.id, "name": b.name} for b in pours[ri.id].bottles],
            "required_ml": pours[ri.id].required_ml,
            "short_ml": pours[ri.id].remaining_ml,
            "status": status,
            "substitute_name": sub_name,
            "substitute_notes": sub_notes,
            "is_garnish": False,
            "is_optional": False,
        })

    # Counts: 'rare' / 'ignored' / 'optional' are effectively-optional for totals
    counted = [i for i in ingredients_status if i["status"] in ("have", "substitute", "missing")]
    matched = sum(1 for i in counted if i["status"] in ("have", "substitute"))
    truly_missing = sum(1 for i in counted if i["status"] == "missing")

    return {
        "matched_count": matched,
        "total_required": len(counted),
        "truly_missing_count": truly_missing,
        "ingredients": ingredients_status,
    }


async def get_similar_recipes(
    session: AsyncSession, recipe_id: int, limit: int = 4
) -> list[dict]:
    """Find recipes sharing the most ingredients with the given recipe."""
    all_ings = await _load_all_ingredients(session)

    # Load target recipe
    result = await session.execute(
        select(Recipe).options(selectinload(Recipe.ingredients))
        .where(Recipe.id == recipe_id)
    )
    target = result.scalars().first()
    if not target:
        return []

    # Get target's ingredient ancestor sets for broader matching
    target_ing_families: set[int] = set()
    for ri in target.ingredients:
        current = all_ings.get(ri.ingredient_id)
        while current:
            target_ing_families.add(current.id)
            current = all_ings.get(current.parent_id) if current.parent_id else None

    # Load all other recipes
    result = await session.execute(
        select(Recipe).options(selectinload(Recipe.ingredients))
        .where(Recipe.id != recipe_id)
    )
    candidates = result.scalars().all()

    scored = []
    for recipe in candidates:
        overlap = 0
        for ri in recipe.ingredients:
            if ri.is_garnish:
                continue
            # Check if this ingredient or any ancestor is in the target's family
            current = all_ings.get(ri.ingredient_id)
            while current:
                if current.id in target_ing_families:
                    overlap += 1
                    break
                current = all_ings.get(current.parent_id) if current.parent_id else None

        if overlap > 0:
            # Bonus for same category
            cat_bonus = 1 if recipe.category == target.category else 0
            scored.append((overlap + cat_bonus * 0.5, recipe))

    scored.sort(key=lambda x: -x[0])
    return [_recipe_summary(r) for _, r in scored[:limit]]


def _recipe_summary(recipe: Recipe) -> dict:
    """Lightweight recipe dict for suggestion results."""
    return {
        "id": recipe.id,
        "name": recipe.name,
        "slug": recipe.slug,
        "category": recipe.category,
        "glass_type": recipe.glass_type,
        "image_url": recipe.image_url,
        "color_hex": recipe.color_hex,
        "is_favorite": recipe.is_favorite,
        "times_made": recipe.times_made,
        "ingredient_count": len(recipe.ingredients) if recipe.ingredients else 0,
    }
