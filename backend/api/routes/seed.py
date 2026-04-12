"""Data seeding / import endpoints."""
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.services.import_pipeline import import_from_cocktaildb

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
