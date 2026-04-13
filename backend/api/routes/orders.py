"""Order queue endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas.orders import OrderCreate, OrderStatusUpdate
from backend.database import get_session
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
    # Auto-link to active party session
    current = await party_service.get_current(session)
    session_id = None
    if current and current.get("active"):
        session_id = current["session"]["id"]

    try:
        order = await order_service.create_order(
            session,
            recipe_id=body.recipe_id,
            guest_name=body.guest_name,
            notes=body.notes,
            session_id=session_id,
        )
        return order
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/queue")
async def get_queue(session: AsyncSession = Depends(get_session)) -> dict:
    """Get active orders (pending + making) for current session."""
    current = await party_service.get_current(session)
    session_id = None
    if current and current.get("active"):
        session_id = current["session"]["id"]

    orders = await order_service.get_queue(session, session_id)
    return {"orders": orders, "count": len(orders)}


@router.patch("/{order_id}/status")
async def update_status(
    order_id: int,
    body: OrderStatusUpdate,
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Host updates order status."""
    try:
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
        result = await order_service.cancel_order(session, order_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not result:
        raise HTTPException(status_code=404, detail="Order not found")
    return result
