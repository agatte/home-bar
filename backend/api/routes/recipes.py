"""Recipe endpoints."""
import re

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas.recipes import RecipeCreate, RecipeUpdate
from backend.database import get_session
from backend.models import Ingredient, Recipe, RecipeIngredient
from backend.services import ingredient_service, suggestion_engine

router = APIRouter(prefix="/api/recipes", tags=["recipes"])


def _slugify(name: str) -> str:
    """Generate a URL-safe slug from a recipe name."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "recipe"


def _recipe_dict(recipe: Recipe, ingredients: list[dict] | None = None) -> dict:
    """Serialize a recipe to a dict."""
    return {
        "id": recipe.id,
        "name": recipe.name,
        "slug": recipe.slug,
        "category": recipe.category,
        "glass_type": recipe.glass_type,
        "instructions": recipe.instructions,
        "notes": recipe.notes,
        "image_url": recipe.image_url,
        "color_hex": recipe.color_hex,
        "source": recipe.source,
        "source_id": recipe.source_id,
        "is_favorite": recipe.is_favorite,
        "times_made": recipe.times_made,
        "ingredient_count": len(ingredients) if ingredients is not None else 0,
        "ingredients": ingredients,
        "created_at": recipe.created_at.isoformat() if recipe.created_at else None,
        "updated_at": recipe.updated_at.isoformat() if recipe.updated_at else None,
    }


async def _get_recipe_ingredients(
    session: AsyncSession, recipe_id: int
) -> list[dict]:
    """Get ingredients for a recipe with their names."""
    result = await session.execute(
        select(RecipeIngredient)
        .where(RecipeIngredient.recipe_id == recipe_id)
        .order_by(RecipeIngredient.sort_order)
    )
    items = result.scalars().all()

    ing_ids = {ri.ingredient_id for ri in items}
    ing_result = await session.execute(
        select(Ingredient).where(Ingredient.id.in_(ing_ids)) if ing_ids else select(Ingredient).where(False)
    )
    ing_map = {i.id: i.name for i in ing_result.scalars().all()}

    return [
        {
            "id": ri.id,
            "ingredient_id": ri.ingredient_id,
            "ingredient_name": ing_map.get(ri.ingredient_id, "Unknown"),
            "amount": ri.amount,
            "unit": ri.unit,
            "original_text": ri.original_text,
            "is_optional": ri.is_optional,
            "is_garnish": ri.is_garnish,
            "sort_order": ri.sort_order,
        }
        for ri in items
    ]


@router.get("/")
async def list_recipes(
    search: str | None = Query(None),
    category: str | None = Query(None),
    is_favorite: bool | None = Query(None),
    source: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """List recipes with optional filters."""
    query = select(Recipe)

    if search:
        query = query.where(func.lower(Recipe.name).contains(search.lower()))
    if category:
        query = query.where(Recipe.category == category)
    if is_favorite is not None:
        query = query.where(Recipe.is_favorite == is_favorite)
    if source:
        query = query.where(Recipe.source == source)

    # Count
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await session.execute(count_query)
    total = count_result.scalar() or 0

    # Paginate
    query = query.order_by(Recipe.name).offset(offset).limit(limit)
    result = await session.execute(query)
    recipes = result.scalars().all()

    # Get ingredient counts
    recipe_list = []
    for recipe in recipes:
        ing_count_result = await session.execute(
            select(func.count())
            .where(RecipeIngredient.recipe_id == recipe.id)
        )
        count = ing_count_result.scalar() or 0
        d = _recipe_dict(recipe, ingredients=None)
        d["ingredient_count"] = count
        d.pop("ingredients")
        recipe_list.append(d)

    return {"recipes": recipe_list, "total": total, "limit": limit, "offset": offset}


@router.post("/", status_code=201)
async def create_recipe(
    body: RecipeCreate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Create a new recipe with ingredients."""
    # Check unique name
    existing = await session.execute(
        select(Recipe).where(func.lower(Recipe.name) == body.name.lower())
    )
    if existing.scalars().first():
        raise HTTPException(status_code=409, detail="Recipe with this name already exists")

    slug = _slugify(body.name)
    # Ensure slug uniqueness
    slug_check = await session.execute(
        select(Recipe).where(Recipe.slug == slug)
    )
    if slug_check.scalars().first():
        slug = f"{slug}-{hash(body.name) % 10000}"

    recipe = Recipe(
        name=body.name,
        slug=slug,
        category=body.category,
        glass_type=body.glass_type,
        instructions=body.instructions,
        notes=body.notes,
        image_url=body.image_url,
        color_hex=body.color_hex,
        source=body.source,
        source_id=body.source_id,
    )
    session.add(recipe)
    await session.flush()

    for ri in body.ingredients:
        session.add(RecipeIngredient(
            recipe_id=recipe.id,
            ingredient_id=ri.ingredient_id,
            amount=ri.amount,
            unit=ri.unit,
            original_text=ri.original_text,
            is_optional=ri.is_optional,
            is_garnish=ri.is_garnish,
            sort_order=ri.sort_order,
        ))

    await session.commit()
    await session.refresh(recipe)

    ingredients = await _get_recipe_ingredients(session, recipe.id)
    return _recipe_dict(recipe, ingredients)


@router.get("/{id_or_slug}")
async def get_recipe(
    id_or_slug: str,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Get a recipe by ID or slug, with full ingredients."""
    # Try ID first
    try:
        recipe_id = int(id_or_slug)
        result = await session.execute(
            select(Recipe).where(Recipe.id == recipe_id)
        )
    except ValueError:
        result = await session.execute(
            select(Recipe).where(Recipe.slug == id_or_slug)
        )

    recipe = result.scalars().first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    ingredients = await _get_recipe_ingredients(session, recipe.id)
    return _recipe_dict(recipe, ingredients)


@router.put("/{recipe_id}")
async def update_recipe(
    recipe_id: int,
    body: RecipeUpdate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Update a recipe. If ingredients provided, replaces all."""
    result = await session.execute(select(Recipe).where(Recipe.id == recipe_id))
    recipe = result.scalars().first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    update_data = body.model_dump(exclude_unset=True)
    new_ingredients = update_data.pop("ingredients", None)

    # Update slug if name changed
    if "name" in update_data:
        update_data["slug"] = _slugify(update_data["name"])

    for key, value in update_data.items():
        setattr(recipe, key, value)

    # Replace ingredients if provided
    if new_ingredients is not None:
        # Delete old
        old_result = await session.execute(
            select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe_id)
        )
        for old_ri in old_result.scalars().all():
            await session.delete(old_ri)

        # Insert new
        for ri_data in new_ingredients:
            session.add(RecipeIngredient(
                recipe_id=recipe_id,
                ingredient_id=ri_data["ingredient_id"],
                amount=ri_data.get("amount"),
                unit=ri_data.get("unit"),
                original_text=ri_data.get("original_text"),
                is_optional=ri_data.get("is_optional", False),
                is_garnish=ri_data.get("is_garnish", False),
                sort_order=ri_data.get("sort_order", 0),
            ))

    await session.commit()
    await session.refresh(recipe)

    ingredients = await _get_recipe_ingredients(session, recipe.id)
    return _recipe_dict(recipe, ingredients)


@router.delete("/{recipe_id}")
async def delete_recipe(
    recipe_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Delete a recipe."""
    result = await session.execute(select(Recipe).where(Recipe.id == recipe_id))
    recipe = result.scalars().first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    await session.delete(recipe)
    await session.commit()
    return {"status": "ok", "message": f"Recipe '{recipe.name}' deleted"}


@router.post("/{recipe_id}/favorite")
async def toggle_favorite(
    recipe_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Toggle recipe favorite status."""
    result = await session.execute(select(Recipe).where(Recipe.id == recipe_id))
    recipe = result.scalars().first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    recipe.is_favorite = not recipe.is_favorite
    await session.commit()
    return {"id": recipe.id, "is_favorite": recipe.is_favorite}


@router.get("/{recipe_id}/scale")
async def scale_recipe(
    recipe_id: int,
    servings: float = Query(1, ge=0.5, le=50),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Return a recipe with scaled ingredient amounts."""
    result = await session.execute(select(Recipe).where(Recipe.id == recipe_id))
    recipe = result.scalars().first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")

    ingredients = await _get_recipe_ingredients(session, recipe.id)

    # Scale amounts
    for ing in ingredients:
        if ing["amount"] is not None and not ing["is_garnish"]:
            ing["amount"] = round(ing["amount"] * servings, 2)

    d = _recipe_dict(recipe, ingredients)
    d["servings"] = servings
    return d


@router.get("/{recipe_id}/availability")
async def get_availability(
    recipe_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Check ingredient availability for a recipe against current inventory."""
    result = await suggestion_engine.get_recipe_availability(session, recipe_id)
    if not result:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return result


@router.get("/{recipe_id}/similar")
async def get_similar(
    recipe_id: int,
    limit: int = Query(4, ge=1, le=10),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Get similar cocktails based on shared ingredients."""
    recipes = await suggestion_engine.get_similar_recipes(session, recipe_id, limit)
    return {"recipes": recipes, "count": len(recipes)}
