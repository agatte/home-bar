"""Suggestion engine endpoints — 'What Can I Make?'."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.services import suggestion_engine

router = APIRouter(prefix="/api/suggestions", tags=["suggestions"])


@router.get("")
async def get_suggestions(
    max_missing: int = Query(0, ge=0, le=5),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Get recipes ranked by availability with current inventory."""
    suggestions = await suggestion_engine.get_suggestions(session, max_missing)
    return {"suggestions": suggestions, "count": len(suggestions)}


@router.get("/random")
async def get_random(session: AsyncSession = Depends(get_session)) -> dict:
    """Get a random fully-makeable cocktail."""
    result = await suggestion_engine.get_random_makeable(session)
    if not result:
        raise HTTPException(
            status_code=404,
            detail="No fully makeable cocktails found. Add more bottles to your inventory!",
        )
    return result


@router.get("/cocktail-of-the-day")
async def get_cocktail_of_the_day(
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Get today's featured cocktail (stable for the calendar day)."""
    result = await suggestion_engine.get_cocktail_of_the_day(session)
    if not result:
        raise HTTPException(
            status_code=404,
            detail="No recipes available yet.",
        )
    return result


@router.get("/shopping-list")
async def get_shopping_list(
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Get ingredients ranked by how many recipes they'd unlock."""
    items = await suggestion_engine.get_shopping_list(session)
    return {"items": items, "count": len(items)}
