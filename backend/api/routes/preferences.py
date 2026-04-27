"""User preferences endpoints — ignored ingredients."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.services import preferences_service

router = APIRouter(prefix="/api/preferences", tags=["preferences"])


class IgnoreBody(BaseModel):
    ingredient_id: int


@router.get("/ignored")
async def list_ignored(session: AsyncSession = Depends(get_session)) -> dict:
    """Return the user's ignored ingredients."""
    items = await preferences_service.get_ignored_with_details(session)
    return {"ingredients": items, "count": len(items)}


@router.post("/ignored", status_code=201)
async def add_ignored(
    body: IgnoreBody,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Mark an ingredient as ignored ('I'll never have this' for matching purposes)."""
    ing = await preferences_service.ingredient_exists(session, body.ingredient_id)
    if not ing:
        raise HTTPException(status_code=404, detail="Ingredient not found")
    ids = await preferences_service.add_ignored(session, body.ingredient_id)
    return {"ignored_ids": sorted(ids)}


@router.delete("/ignored/{ingredient_id}")
async def remove_ignored(
    ingredient_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Remove an ingredient from the ignore list."""
    ids = await preferences_service.remove_ignored(session, ingredient_id)
    return {"ignored_ids": sorted(ids)}
