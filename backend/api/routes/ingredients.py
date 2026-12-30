"""Ingredient hierarchy endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas.ingredients import IngredientCreate, IngredientUpdate
from backend.database import get_session
from backend.models import Ingredient
from backend.services import ingredient_service

router = APIRouter(prefix="/api/ingredients", tags=["ingredients"])


@router.get("/")
async def list_ingredients(
    search: str | None = Query(None, description="Search by name"),
    category: str | None = Query(None, description="Filter by category"),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """List ingredients with optional search and category filter."""
    if search:
        ingredients = await ingredient_service.search(session, search)
    else:
        ingredients = await ingredient_service.get_all(session)

    if category:
        ingredients = [i for i in ingredients if i.category == category]

    return {
        "ingredients": [
            {
                "id": i.id,
                "name": i.name,
                "category": i.category,
                "parent_id": i.parent_id,
                "strength": i.strength,
                "description": i.description,
            }
            for i in ingredients
        ],
        "count": len(ingredients),
    }


@router.get("/tree")
async def get_tree(
    only_in_recipes: bool = Query(
        False, description="Show recipe ingredients and active stock with their ancestors"
    ),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Return the ingredient hierarchy as a nested tree."""
    if only_in_recipes:
        tree = await ingredient_service.get_recipe_referenced_tree(session)
    else:
        tree = await ingredient_service.get_tree(session)
    return {"tree": tree}


@router.get("/{ingredient_id}")
async def get_ingredient(
    ingredient_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Get a single ingredient with children and substitutions."""
    ing = await ingredient_service.get_by_id(session, ingredient_id)
    if not ing:
        raise HTTPException(status_code=404, detail="Ingredient not found")

    subs = await ingredient_service.get_substitutions(session, ingredient_id)

    # Get direct children
    all_ings = await ingredient_service.get_all(session)
    children = [
        {"id": c.id, "name": c.name, "category": c.category}
        for c in all_ings
        if c.parent_id == ingredient_id
    ]

    return {
        "id": ing.id,
        "name": ing.name,
        "category": ing.category,
        "parent_id": ing.parent_id,
        "strength": ing.strength,
        "description": ing.description,
        "children": children,
        "substitutions": subs,
    }


@router.post("/", status_code=201)
async def create_ingredient(
    body: IngredientCreate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Create a new ingredient node in the hierarchy."""
    if body.parent_id:
        parent = await ingredient_service.get_by_id(session, body.parent_id)
        if not parent:
            raise HTTPException(status_code=404, detail="Parent ingredient not found")

    ing = Ingredient(
        name=body.name,
        category=body.category,
        parent_id=body.parent_id,
        description=body.description,
        strength=body.strength,
    )
    session.add(ing)
    await session.commit()
    await session.refresh(ing)

    return {
        "id": ing.id,
        "name": ing.name,
        "category": ing.category,
        "parent_id": ing.parent_id,
    }


@router.put("/{ingredient_id}")
async def update_ingredient(
    ingredient_id: int,
    body: IngredientUpdate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Update an ingredient."""
    ing = await ingredient_service.get_by_id(session, ingredient_id)
    if not ing:
        raise HTTPException(status_code=404, detail="Ingredient not found")

    update_data = body.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(ing, key, value)

    await session.commit()
    await session.refresh(ing)

    return {
        "id": ing.id,
        "name": ing.name,
        "category": ing.category,
        "parent_id": ing.parent_id,
        "strength": ing.strength,
        "description": ing.description,
    }
