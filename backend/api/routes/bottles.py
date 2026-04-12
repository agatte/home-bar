"""Bottle inventory endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas.bottles import BottleCreate, BottleUpdate, StockAdjust
from backend.database import get_session
from backend.models import Bottle, Ingredient
from backend.services import ingredient_service, inventory_service

router = APIRouter(prefix="/api/bottles", tags=["bottles"])


class BarcodeScan(BaseModel):
    """Schema for barcode scan request."""

    barcode: str


def _bottle_dict(bottle: Bottle, ingredient_name: str | None = None) -> dict:
    """Serialize a bottle to a dict."""
    return {
        "id": bottle.id,
        "name": bottle.name,
        "ingredient_id": bottle.ingredient_id,
        "ingredient_name": ingredient_name,
        "brand": bottle.brand,
        "volume_ml": bottle.volume_ml,
        "current_amount_pct": bottle.current_amount_pct,
        "cost": bottle.cost,
        "purchase_date": bottle.purchase_date.isoformat() if bottle.purchase_date else None,
        "barcode": bottle.barcode,
        "notes": bottle.notes,
        "is_active": bottle.is_active,
        "low_stock_threshold": bottle.low_stock_threshold,
        "created_at": bottle.created_at.isoformat() if bottle.created_at else None,
        "updated_at": bottle.updated_at.isoformat() if bottle.updated_at else None,
    }


@router.get("/")
async def list_bottles(
    search: str | None = Query(None),
    category: str | None = Query(None),
    ingredient_id: int | None = Query(None),
    low_stock: bool = Query(False),
    is_active: bool = Query(True),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """List bottles with optional filters."""
    query = select(Bottle).where(Bottle.is_active == is_active)

    if search:
        query = query.where(Bottle.name.ilike(f"%{search}%"))
    if ingredient_id:
        child_ids = await ingredient_service.get_children_ids(session, ingredient_id)
        query = query.where(Bottle.ingredient_id.in_(child_ids))
    if low_stock:
        query = query.where(Bottle.current_amount_pct <= Bottle.low_stock_threshold)

    query = query.order_by(Bottle.name)
    result = await session.execute(query)
    bottles = result.scalars().all()

    # Join ingredient names
    ing_ids = {b.ingredient_id for b in bottles}
    ing_result = await session.execute(
        select(Ingredient).where(Ingredient.id.in_(ing_ids))
    )
    ing_map = {i.id: i.name for i in ing_result.scalars().all()}

    if category:
        # Filter by ingredient category
        cat_result = await session.execute(
            select(Ingredient).where(Ingredient.category == category)
        )
        cat_ids = {i.id for i in cat_result.scalars().all()}
        bottles = [b for b in bottles if b.ingredient_id in cat_ids]

    return {
        "bottles": [_bottle_dict(b, ing_map.get(b.ingredient_id)) for b in bottles],
        "count": len(bottles),
    }


@router.post("/scan")
async def scan_barcode(
    body: BarcodeScan,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Look up a barcode via Open Food Facts and return prefilled bottle fields."""
    barcode_service = getattr(request.app.state, "barcode_service", None)
    if not barcode_service:
        raise HTTPException(status_code=503, detail="Barcode service not available")

    result = await barcode_service.lookup(body.barcode, session)
    if not result:
        raise HTTPException(status_code=404, detail="Product not found for this barcode")

    return result


@router.get("/low-stock")
async def get_low_stock(session: AsyncSession = Depends(get_session)) -> dict:
    """Get bottles below their low-stock threshold."""
    bottles = await inventory_service.get_low_stock(session)
    ing_ids = {b.ingredient_id for b in bottles}
    ing_result = await session.execute(
        select(Ingredient).where(Ingredient.id.in_(ing_ids)) if ing_ids else select(Ingredient).where(False)
    )
    ing_map = {i.id: i.name for i in ing_result.scalars().all()}

    return {
        "bottles": [_bottle_dict(b, ing_map.get(b.ingredient_id)) for b in bottles],
        "count": len(bottles),
    }


@router.post("/", status_code=201)
async def create_bottle(
    body: BottleCreate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Add a new bottle to inventory."""
    ing = await ingredient_service.get_by_id(session, body.ingredient_id)
    if not ing:
        raise HTTPException(status_code=404, detail="Ingredient not found")

    bottle = Bottle(**body.model_dump())
    session.add(bottle)
    await session.commit()
    await session.refresh(bottle)

    return _bottle_dict(bottle, ing.name)


@router.get("/{bottle_id}")
async def get_bottle(
    bottle_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Get a single bottle."""
    result = await session.execute(select(Bottle).where(Bottle.id == bottle_id))
    bottle = result.scalars().first()
    if not bottle:
        raise HTTPException(status_code=404, detail="Bottle not found")

    ing = await ingredient_service.get_by_id(session, bottle.ingredient_id)
    return _bottle_dict(bottle, ing.name if ing else None)


@router.put("/{bottle_id}")
async def update_bottle(
    bottle_id: int,
    body: BottleUpdate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Update a bottle."""
    result = await session.execute(select(Bottle).where(Bottle.id == bottle_id))
    bottle = result.scalars().first()
    if not bottle:
        raise HTTPException(status_code=404, detail="Bottle not found")

    update_data = body.model_dump(exclude_unset=True)
    if "ingredient_id" in update_data:
        ing = await ingredient_service.get_by_id(session, update_data["ingredient_id"])
        if not ing:
            raise HTTPException(status_code=404, detail="Ingredient not found")

    for key, value in update_data.items():
        setattr(bottle, key, value)

    await session.commit()
    await session.refresh(bottle)

    ing = await ingredient_service.get_by_id(session, bottle.ingredient_id)
    return _bottle_dict(bottle, ing.name if ing else None)


@router.delete("/{bottle_id}")
async def delete_bottle(
    bottle_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Soft-delete a bottle."""
    result = await session.execute(select(Bottle).where(Bottle.id == bottle_id))
    bottle = result.scalars().first()
    if not bottle:
        raise HTTPException(status_code=404, detail="Bottle not found")

    bottle.is_active = False
    await session.commit()
    return {"status": "ok", "message": f"Bottle '{bottle.name}' deactivated"}


@router.patch("/{bottle_id}/stock")
async def adjust_stock(
    bottle_id: int,
    body: StockAdjust,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Quick stock adjustment — absolute or delta."""
    bottle = await inventory_service.adjust_stock(
        session, bottle_id, body.amount_pct, body.delta_pct
    )
    if not bottle:
        raise HTTPException(status_code=404, detail="Bottle not found")

    ing = await ingredient_service.get_by_id(session, bottle.ingredient_id)
    return _bottle_dict(bottle, ing.name if ing else None)
