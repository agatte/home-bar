"""Order queue endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas.orders import OrderCreate, OrderStatusUpdate
from backend.database import get_session
from backend.models import Order, Recipe
from backend.services import order_service, party_service

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.get("")
async def list_orders(
    status: str | None = Query(None),
    session_id: int | None = Query(None),
    guest_name: str | None = Query(None),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """List orders with optional filters."""
    orders = await order_service.get_orders(
        session, session_id=session_id, status=status, guest_name=guest_name
    )
    return {"orders": orders, "count": len(orders)}


@router.post("", status_code=201)
async def create_order(
    body: OrderCreate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Guest places an order."""
    async with party_service.lifecycle_lock:
        current = await party_service.get_current(session)
        if not current["active"]:
            raise HTTPException(409, "The bar is closed.")
        party = current["session"]
        if body.session_id is not None and body.session_id != party["id"]:
            raise HTTPException(409, "The party has changed. Reload the menu.")
        if party["menu_recipe_ids"] is not None and body.recipe_id not in party["menu_recipe_ids"]:
            raise HTTPException(409, "This drink is no longer on the menu.")
        try:
            return await order_service.create_order(
                session, recipe_id=body.recipe_id, guest_name=body.guest_name,
                notes=body.notes, session_id=party["id"],
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e)) from e


@router.get("/queue")
async def get_queue(session: AsyncSession = Depends(get_session)) -> dict:
    """Only this party's pending, making and ready drinks."""
    current = await party_service.get_current(session)
    orders = await order_service.get_queue(session, current["session"]["id"]) if current["active"] else []
    return {"orders": orders, "count": len(orders)}


@router.get("/{order_id}/progress")
async def order_progress(order_id: int, session: AsyncSession = Depends(get_session)) -> dict:
    """HomeHub checks invitation ownership before looking up a ticket on the LAN."""
    result = await session.execute(
        select(Order.id, Order.session_id, Order.status, Recipe.name.label("recipe_name"))
        .join(Recipe, Recipe.id == Order.recipe_id)
        .where(Order.id == order_id)
    )
    ticket = result.mappings().first()
    if not ticket:
        raise HTTPException(404, "Order not found")
    return dict(ticket)


@router.patch("/{order_id}/status")
async def update_status(
    order_id: int,
    body: OrderStatusUpdate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Host updates order status."""
    try:
        async with party_service.lifecycle_lock:
            result = await order_service.update_status(session, order_id, body.status)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    return result


@router.post("/{order_id}/complete")
async def complete_order(
    order_id: int,
    deduct_stock: bool = Query(False),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Mark order as delivered, optionally deduct inventory."""
    try:
        async with party_service.lifecycle_lock:
            result = await order_service.complete_order(session, order_id, deduct_stock)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    return result


@router.delete("/{order_id}")
async def cancel_order(
    order_id: int,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Cancel an order."""
    try:
        async with party_service.lifecycle_lock:
            result = await order_service.cancel_order(session, order_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    return result
