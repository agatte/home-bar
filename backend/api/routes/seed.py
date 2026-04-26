"""Data seeding / import endpoints."""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from backend.database import get_session
from backend.models import Recipe
from backend.services.curated_mocktails_service import CuratedMocktailsService
from backend.services.import_pipeline import (
    import_from_cocktaildb,
    import_recipes,
    infer_cocktail_color,
)

logger = logging.getLogger("home_bar.seed")

router = APIRouter(prefix="/api/seed", tags=["seed"])


@router.post("/cocktaildb")
async def seed_from_cocktaildb(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Import recipes from TheCocktailDB. This can take a few minutes."""
    cocktaildb_service = getattr(request.app.state, "cocktaildb_service", None)
    if not cocktaildb_service:
        raise HTTPException(status_code=503, detail="CocktailDB service not available")

    stats = await import_from_cocktaildb(cocktaildb_service, session)
    return {"status": "ok", **stats}


@router.post("/mocktails")
async def seed_mocktails(
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Import the curated mocktail recipes from data/mocktails.json."""
    service = CuratedMocktailsService()
    stats = await import_recipes(service, session, source_name="mocktails_curated")
    return {"status": "ok", **stats}


@router.get("/cocktaildb/search")
async def search_cocktaildb(
    q: str = Query(..., description="Search query"),
    request: Request = None,
) -> dict:
    """Preview search results from CocktailDB before importing."""
    cocktaildb_service = getattr(request.app.state, "cocktaildb_service", None)
    if not cocktaildb_service:
        raise HTTPException(status_code=503, detail="CocktailDB service not available")

    drinks = await cocktaildb_service.search_by_name(q)
    return {
        "results": drinks,
        "count": len(drinks),
    }


@router.post("/backfill-colors")
async def backfill_colors(session: AsyncSession = Depends(get_session)) -> dict:
    """Backfill color_hex for recipes that don't have one."""
    result = await session.execute(
        select(Recipe)
        .options(selectinload(Recipe.ingredients))
        .where(Recipe.color_hex.is_(None))
    )
    recipes = result.scalars().all()
    updated = 0

    # Load all ingredients for name lookup
    from backend.models import Ingredient
    all_ing_result = await session.execute(select(Ingredient))
    ing_name_map = {i.id: i.name for i in all_ing_result.scalars().all()}

    for recipe in recipes:
        ings = [
            {"name": ing_name_map.get(ri.ingredient_id, "")}
            for ri in recipe.ingredients
        ]
        color = infer_cocktail_color(ings, recipe.category)
        if color:
            recipe.color_hex = color
            updated += 1

    await session.commit()
    logger.info(f"Backfilled colors for {updated} recipes")
    return {"status": "ok", "updated": updated}
