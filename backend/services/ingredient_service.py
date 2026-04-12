"""Ingredient hierarchy business logic."""
import logging
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Ingredient, IngredientSubstitution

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
