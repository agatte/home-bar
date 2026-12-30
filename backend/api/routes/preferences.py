"""User preferences endpoints — ignored ingredients."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models import AppSetting, Ingredient
from backend.services import inventory_service, preferences_service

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


@router.get("/shopping")
async def shopping(session: AsyncSession = Depends(get_session)) -> dict:
    """Explicit host picks stay separate from the automatic shopping suggestions."""
    keys = await session.scalars(select(AppSetting.key).where(
        AppSetting.key.startswith("shopping:"), AppSetting.value["saved"].as_boolean().is_(True)
    ))
    ids = {int(key.split(":")[1]) for key in keys} - await inventory_service.staple_ids(session)
    rows = await session.scalars(select(Ingredient).where(Ingredient.id.in_(ids)).order_by(Ingredient.name))
    return {"items": [{"id": item.id, "name": item.name} for item in rows]}


@router.put("/shopping/{ingredient_id}")
async def set_shopping(ingredient_id: int, saved: bool, session: AsyncSession = Depends(get_session)) -> dict:
    """Store one flag per ingredient so edits from two screens cannot overwrite unrelated picks."""
    if not await preferences_service.ingredient_exists(session, ingredient_id):
        raise HTTPException(404, "Ingredient not found")
    statement = insert(AppSetting).values(key=f"shopping:{ingredient_id}", value={"saved": saved})
    await session.execute(statement.on_conflict_do_update(
        index_elements=[AppSetting.key], set_={"value": statement.excluded.value}
    ))
    await session.commit()
    return {"saved": saved}


@router.get("/staples")
async def staples(session: AsyncSession = Depends(get_session)):
    setting = await session.get(AppSetting, "pantry")
    selected = set(setting.value["names"]) if setting else set()
    ingredients = await session.scalars(select(Ingredient).order_by(Ingredient.name))
    return {"items": [{"name": i.name, "enabled": i.name.strip().casefold() in selected} for i in ingredients
                      if i.name.strip().casefold() in inventory_service.PANTRY]}


@router.put("/staples")
async def set_staples(names: list[str], session: AsyncSession = Depends(get_session)):
    selected = {name.strip().casefold() for name in names}
    if not selected <= inventory_service.PANTRY:
        raise HTTPException(422, "Choose from the pantry list")
    statement = insert(AppSetting).values(key="pantry", value={"names": sorted(selected)})
    await session.execute(statement.on_conflict_do_update(
        index_elements=[AppSetting.key], set_={"value": statement.excluded.value}
    ))
    await session.commit()
    return await staples(session)
