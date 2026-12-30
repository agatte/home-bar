"""Recipe endpoints."""
import re

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas.recipes import RecipeCreate, RecipeUpdate
from backend.database import get_session
from backend.models import Ingredient, Recipe, RecipeIngredient
from backend.services import (
    flavors,
    ingredient_service,
    inventory_service,
    suggestion_engine,
)

VALID_SORT_OPTIONS = {"name", "newest", "most_made", "fewest_ingredients"}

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
        "flavors": flavors.profile(
            i["ingredient_name"] for i in ingredients or [] if not i["is_garnish"] and not i["is_optional"]
        ),
        "created_at": recipe.created_at.isoformat() if recipe.created_at else None,
        "updated_at": recipe.updated_at.isoformat() if recipe.updated_at else None,
    }


async def _get_recipe_ingredients(
    session: AsyncSession, recipe: Recipe
) -> list[dict]:
    """Get ingredients for a recipe with their names."""
    result = await session.execute(
        select(RecipeIngredient)
        .where(RecipeIngredient.recipe_id == recipe.id)
        .order_by(RecipeIngredient.sort_order)
    )
    items = result.scalars().all()

    ing_ids = {ri.ingredient_id for ri in items}
    ing_result = await session.execute(
        select(Ingredient).where(Ingredient.id.in_(ing_ids)) if ing_ids else select(Ingredient).where(False)
    )
    ing_map = {i.id: inventory_service.recipe_label(recipe, i.name) for i in ing_result.scalars().all()}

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
    flavor: str | None = Query(None),
    category: str | None = Query(None),
    is_favorite: bool | None = Query(None),
    source: str | None = Query(None),
    spirit: str | None = Query(None),
    glass_type: str | None = Query(None),
    makeable: bool | None = Query(None),
    strict: bool = Query(False),
    max_missing: int = Query(0, ge=0, le=3),
    sort_by: str = Query("name"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """List recipes with optional filters."""
    # Ingredient count subquery (fixes N+1)
    ing_count_sq = (
        select(
            RecipeIngredient.recipe_id,
            func.count().label("ing_count"),
        )
        .group_by(RecipeIngredient.recipe_id)
        .subquery()
    )

    query = (
        select(Recipe, func.coalesce(ing_count_sq.c.ing_count, 0).label("ing_count"))
        .outerjoin(ing_count_sq, Recipe.id == ing_count_sq.c.recipe_id)
    )

    # Match flavor before pagination. A small, single projection avoids a query per recipe.
    async def profiles(ids=None):
        lines = select(
            RecipeIngredient.recipe_id, Ingredient.name, RecipeIngredient.is_garnish,
            RecipeIngredient.is_optional,
        ).join(Ingredient, Ingredient.id == RecipeIngredient.ingredient_id)
        if ids is not None:
            lines = lines.where(RecipeIngredient.recipe_id.in_(ids))
        names: dict[int, list[str]] = {}
        required: dict[int, list[str]] = {}
        for rid, name, garnish, optional in await session.execute(lines):
            names.setdefault(rid, []).append(name)
            if not garnish and not optional:
                required.setdefault(rid, []).append(name)
        return names, {rid: flavors.profile(items) for rid, items in required.items()}

    if search or flavor:
        names, tags = await profiles()
        if flavor:
            matching = [rid for rid, labels in tags.items()
                        if flavor.casefold() in {label.casefold() for label in labels}]
            query = query.where(Recipe.id.in_(matching))
        for term in (search or "").casefold().split():
            matching = [rid for rid, items in names.items()
                        if any(term in item.casefold() for item in items + tags.get(rid, []))]
            query = query.where(
                func.lower(Recipe.name).contains(term, autoescape=True)
                | Recipe.id.in_(matching)
            )
    if category:
        query = query.where(Recipe.category == category)
    if is_favorite is not None:
        query = query.where(Recipe.is_favorite == is_favorite)
    if source:
        query = query.where(Recipe.source == source)
    if glass_type:
        query = query.where(Recipe.glass_type == glass_type)

    # Makeable filter — uses suggestion engine
    if makeable:
        makeable_ids = await suggestion_engine.get_makeable_recipe_ids(
            session, max_missing, strict=strict
        )
        if not makeable_ids:
            return {"recipes": [], "total": 0, "limit": limit, "offset": offset}
        query = query.where(Recipe.id.in_(makeable_ids))

    # Spirit filter — find recipes containing an ingredient in the spirit family
    if spirit:
        # Find the spirit family ingredient by name
        spirit_result = await session.execute(
            select(Ingredient).where(func.lower(Ingredient.name) == spirit.lower())
        )
        spirit_ing = spirit_result.scalars().first()
        if spirit_ing:
            family_ids = await ingredient_service.get_children_ids(
                session, spirit_ing.id
            )
            # Subquery: recipe IDs that contain an ingredient in this family
            spirit_recipe_sq = (
                select(RecipeIngredient.recipe_id)
                .where(RecipeIngredient.ingredient_id.in_(family_ids))
                .distinct()
                .subquery()
            )
            query = query.where(Recipe.id.in_(select(spirit_recipe_sq)))

    # Count (before pagination)
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await session.execute(count_query)
    total = count_result.scalar() or 0

    # Sort
    if sort_by == "newest":
        query = query.order_by(Recipe.created_at.desc())
    elif sort_by == "most_made":
        query = query.order_by(Recipe.times_made.desc(), Recipe.name.asc())
    elif sort_by == "fewest_ingredients":
        query = query.order_by(func.coalesce(ing_count_sq.c.ing_count, 0).asc(), Recipe.name.asc())
    else:
        query = query.order_by(Recipe.name.asc())

    # Paginate
    query = query.offset(offset).limit(limit)
    result = await session.execute(query)
    rows = result.all()

    if not search and not flavor:
        _, tags = await profiles([row[0].id for row in rows])
    recipe_list = []
    for row in rows:
        recipe = row[0]
        count = row[1]
        d = _recipe_dict(recipe, ingredients=None)
        d["ingredient_count"] = count
        d["flavors"] = tags.get(recipe.id, [])
        d.pop("ingredients")
        recipe_list.append(d)

    return {"recipes": recipe_list, "total": total, "limit": limit, "offset": offset}


@router.get("/glass-types")
async def list_glass_types(
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Return distinct glass types across all recipes."""
    result = await session.execute(
        select(Recipe.glass_type)
        .where(Recipe.glass_type.isnot(None))
        .where(Recipe.glass_type != "")
        .distinct()
        .order_by(Recipe.glass_type)
    )
    return {"glass_types": [row[0] for row in result.all()]}


@router.get("/spirit-families")
async def list_spirit_families(
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Return spirit family categories (Whiskey, Vodka, Gin, etc.)."""
    families = await ingredient_service.get_spirit_families(session)
    return {"spirit_families": families}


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

    ingredients = await _get_recipe_ingredients(session, recipe)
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

    ingredients = await _get_recipe_ingredients(session, recipe)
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

    ingredients = await _get_recipe_ingredients(session, recipe)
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

    ingredients = await _get_recipe_ingredients(session, recipe)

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
    servings: int = Query(1, ge=1, le=50),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Check ingredient availability for a recipe against current inventory."""
    result = await suggestion_engine.get_recipe_availability(session, recipe_id, servings=servings)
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
