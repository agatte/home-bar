"""Ingredient hierarchy business logic."""
import logging
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Bottle, Ingredient, IngredientSubstitution, RecipeIngredient

logger = logging.getLogger("home_bar.ingredients")


async def get_all(session: AsyncSession) -> list[Ingredient]:
    """Return all ingredients as a flat list."""
    result = await session.execute(
        select(Ingredient).order_by(Ingredient.name)
    )
    return list(result.scalars().all())


async def get_by_id(session: AsyncSession, ingredient_id: int) -> Optional[Ingredient]:
    """Get a single ingredient by ID."""
    result = await session.execute(
        select(Ingredient).where(Ingredient.id == ingredient_id)
    )
    return result.scalars().first()


async def search(session: AsyncSession, query: str) -> list[Ingredient]:
    """Case-insensitive name search."""
    result = await session.execute(
        select(Ingredient)
        .where(func.lower(Ingredient.name).contains(query.lower()))
        .order_by(Ingredient.name)
    )
    return list(result.scalars().all())


async def get_tree(session: AsyncSession) -> list[dict]:
    """Build the full ingredient hierarchy as nested dicts."""
    all_ingredients = await get_all(session)
    return _build_tree(all_ingredients)


async def get_recipe_referenced_tree(session: AsyncSession) -> list[dict]:
    """Keep ingredients referenced by recipes or active bottles, plus ancestors.

    Any ingredient directly used in a recipe is kept; ancestor nodes are kept
    too so the path from root to a referenced ingredient stays connected.
    """
    all_ingredients = await get_all(session)
    id_to_ing = {ing.id: ing for ing in all_ingredients}

    used_result = await session.execute(
        select(RecipeIngredient.ingredient_id).distinct()
    )
    used_ids = {row[0] for row in used_result.all() if row[0] is not None}

    stocked = await session.scalars(select(Bottle.ingredient_id).where(Bottle.is_active.is_(True)))
    used_ids.update(stocked)

    keep_ids: set[int] = set()
    for ing_id in used_ids:
        current = id_to_ing.get(ing_id)
        while current is not None and current.id not in keep_ids:
            keep_ids.add(current.id)
            if current.parent_id is None:
                break
            current = id_to_ing.get(current.parent_id)

    filtered = [ing for ing in all_ingredients if ing.id in keep_ids]
    return _build_tree(filtered)


def suggested_unit(ingredient):
    name = ingredient.name.strip().casefold()
    if name in {"banana", "banana slices", "apple", "orange", "lemon", "lime", "pear",
                "cherry", "pineapple", "grapefruit", "strawberry", "strawberries", "blueberries",
                "raspberries", "olive", "whole egg", "egg", "egg yolk", "cucumber", "kiwi",
                "mango", "peach", "watermelon", "avocado", "coconut", "sugar cube"}:
        return "count"
    if ingredient.category == "garnish" or name in {
        "sugar", "salt", "honey", "brown sugar", "powdered sugar", "caster sugar", "mint",
        "fresh mint", "basil", "black pepper", "cinnamon", "nutmeg", "ginger", "butter",
        "chocolate", "cocoa powder", "cardamom", "ice", "cold water", "hot water", "water",
        "pepper", "horseradish", "allspice", "baking soda", "cayenne pepper", "vanilla bean", "cloves", "coffee beans", "rosemary", "coriander", "cream of tartar",
    }:
        return "on_hand"
    return "ml"


def _build_tree(ingredients: list[Ingredient]) -> list[dict]:
    """Build nested tree from flat list of ingredients."""
    by_parent: dict[Optional[int], list[Ingredient]] = {}
    for ing in ingredients:
        by_parent.setdefault(ing.parent_id, []).append(ing)

    def _build_node(ing: Ingredient) -> dict:
        node = {
            "id": ing.id,
            "name": ing.name,
            "category": ing.category,
            "suggested_unit": suggested_unit(ing),
            "strength": ing.strength,
            "description": ing.description,
            "parent_id": ing.parent_id,
        }
        children = by_parent.get(ing.id, [])
        if children:
            node["children"] = [_build_node(c) for c in children]
        else:
            node["children"] = []
        return node

    roots = by_parent.get(None, [])
    return [_build_node(r) for r in roots]


async def get_children_ids(session: AsyncSession, ingredient_id: int) -> set[int]:
    """Get all descendant IDs of an ingredient (including itself)."""
    all_ingredients = await get_all(session)
    by_parent: dict[Optional[int], list[Ingredient]] = {}
    for ing in all_ingredients:
        by_parent.setdefault(ing.parent_id, []).append(ing)

    result = {ingredient_id}
    stack = [ingredient_id]
    while stack:
        parent = stack.pop()
        for child in by_parent.get(parent, []):
            result.add(child.id)
            stack.append(child.id)
    return result


async def get_ancestor_ids(session: AsyncSession, ingredient_id: int) -> set[int]:
    """Get all ancestor IDs of an ingredient (including itself)."""
    all_ingredients = await get_all(session)
    id_to_ing = {ing.id: ing for ing in all_ingredients}

    result = {ingredient_id}
    current = id_to_ing.get(ingredient_id)
    while current and current.parent_id:
        result.add(current.parent_id)
        current = id_to_ing.get(current.parent_id)
    return result


async def get_substitutions(
    session: AsyncSession, ingredient_id: int
) -> list[dict]:
    """Get substitution suggestions for an ingredient."""
    result = await session.execute(
        select(IngredientSubstitution)
        .where(IngredientSubstitution.ingredient_id == ingredient_id)
    )
    subs = result.scalars().all()
    output = []
    for sub in subs:
        sub_ing = await get_by_id(session, sub.substitute_id)
        if sub_ing:
            output.append({
                "id": sub.id,
                "substitute_id": sub.substitute_id,
                "substitute_name": sub_ing.name,
                "notes": sub.notes,
            })
    return output


async def get_spirit_families(session: AsyncSession) -> list[dict]:
    """Return second-level children of the 'Spirits' root ingredient.

    These are the broad spirit families: Whiskey, Vodka, Gin, Rum, etc.
    Fetched dynamically from the ingredient hierarchy.
    """
    all_ingredients = await get_all(session)
    by_parent: dict[Optional[int], list[Ingredient]] = {}
    id_to_ing: dict[int, Ingredient] = {}
    for ing in all_ingredients:
        by_parent.setdefault(ing.parent_id, []).append(ing)
        id_to_ing[ing.id] = ing

    # Find the "Spirits" root node
    roots = by_parent.get(None, [])
    spirits_root = None
    for root in roots:
        if root.name.lower() in ("spirits", "spirit"):
            spirits_root = root
            break

    if not spirits_root:
        return []

    # Return its direct children (Whiskey, Vodka, Gin, etc.)
    children = by_parent.get(spirits_root.id, [])
    return [
        {"id": c.id, "name": c.name}
        for c in sorted(children, key=lambda c: c.name)
    ]


async def find_or_create(
    session: AsyncSession,
    name: str,
    category: str = "other",
    parent_id: Optional[int] = None,
) -> Ingredient:
    """Find an ingredient by exact name (case-insensitive) or create it."""
    result = await session.execute(
        select(Ingredient).where(func.lower(Ingredient.name) == name.lower())
    )
    existing = result.scalars().first()
    if existing:
        return existing

    ing = Ingredient(name=name, category=category, parent_id=parent_id)
    session.add(ing)
    await session.flush()
    return ing
