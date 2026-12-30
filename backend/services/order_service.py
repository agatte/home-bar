"""Order queue management — state machine and stock deduction."""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Order, Recipe, RecipeIngredient
from backend.services import home_hub_service, inventory_service

logger = logging.getLogger("home_bar.orders")

# Valid state transitions
_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"making", "cancelled"},
    "making": {"ready", "cancelled"},
    "ready": {"delivered", "cancelled"},
    "delivered": set(),
    "cancelled": set(),
}


async def create_order(
    session: AsyncSession,
    recipe_id: int,
    guest_name: str,
    notes: Optional[str] = None,
    session_id: Optional[int] = None,
) -> dict:
    """Create a new order. Validates recipe exists."""
    result = await session.execute(
        select(Recipe).where(Recipe.id == recipe_id)
    )
    recipe = result.scalars().first()
    if not recipe:
        raise ValueError("Recipe not found")

    order = Order(
        session_id=session_id,
        recipe_id=recipe_id,
        guest_name=guest_name.strip(),
        notes=notes.strip() if notes else None,
        status="pending",
    )
    session.add(order)
    await session.commit()
    await session.refresh(order)

    logger.info(f"New order #{order.id}: {recipe.name} for {guest_name}")
    return _order_dict(order, recipe.name)


async def update_status(
    session: AsyncSession, order_id: int, new_status: str, *, deduct_stock: bool = False
) -> Optional[dict]:
    """Update order status with state machine enforcement."""
    result = await session.execute(
        select(Order).where(Order.id == order_id)
    )
    order = result.scalars().first()
    if not order:
        return None

    valid = _TRANSITIONS.get(order.status, set())
    if new_status not in valid:
        raise ValueError(
            f"Cannot transition from '{order.status}' to '{new_status}'"
        )

    # Claim the transition before any side effects, including on concurrent retries.
    claimed = await session.execute(
        update(Order).where(Order.id == order_id, Order.status == order.status)
        .values(status=new_status)
    )
    if claimed.rowcount != 1:
        await session.rollback()
        raise ValueError("Order changed. Refresh the queue.")
    if new_status == "making":
        order.started_at = datetime.now(timezone.utc)
    elif new_status == "delivered":
        order.completed_at = datetime.now(timezone.utc)

    # Get recipe info (and increment times_made on delivery)
    r = await session.execute(select(Recipe).where(Recipe.id == order.recipe_id))
    recipe = r.scalars().first()
    recipe_name = recipe.name if recipe else "Unknown"

    if new_status == "delivered" and recipe:
        recipe.times_made = (recipe.times_made or 0) + 1
        if deduct_stock:
            await _deduct_stock(session, recipe.id)

    await session.commit()
    await session.refresh(order)

    # Cocktail color lighting — set Hue lights when making starts
    if new_status == "making" and recipe and recipe.color_hex:
        asyncio.create_task(
            home_hub_service.set_cocktail_lights(recipe.color_hex)
        )

    logger.info(f"Order #{order.id} -> {new_status}")
    return _order_dict(order, recipe_name)


async def get_queue(
    session: AsyncSession, session_id: Optional[int] = None
) -> list[dict]:
    """Get active orders (pending + making + ready) sorted by created_at."""
    query = (
        select(Order)
        .where(Order.status.in_(["pending", "making", "ready"]))
        .order_by(Order.created_at)
    )
    if session_id:
        query = query.where(Order.session_id == session_id)

    result = await session.execute(query)
    orders = result.scalars().all()

    # Get recipe names
    recipe_ids = {o.recipe_id for o in orders}
    r = await session.execute(
        select(Recipe).where(Recipe.id.in_(recipe_ids)) if recipe_ids else select(Recipe).where(False)
    )
    recipe_map = {rec.id: rec.name for rec in r.scalars().all()}

    return [_order_dict(o, recipe_map.get(o.recipe_id, "Unknown")) for o in orders]


async def get_orders(
    session: AsyncSession,
    session_id: Optional[int] = None,
    status: Optional[str] = None,
    guest_name: Optional[str] = None,
) -> list[dict]:
    """List orders with optional filters."""
    query = select(Order).order_by(Order.created_at)
    if session_id:
        query = query.where(Order.session_id == session_id)
    if status:
        query = query.where(Order.status == status)
    if guest_name:
        query = query.where(Order.guest_name == guest_name)

    result = await session.execute(query)
    orders = result.scalars().all()

    recipe_ids = {o.recipe_id for o in orders}
    r = await session.execute(
        select(Recipe).where(Recipe.id.in_(recipe_ids)) if recipe_ids else select(Recipe).where(False)
    )
    recipe_map = {rec.id: rec.name for rec in r.scalars().all()}

    return [_order_dict(o, recipe_map.get(o.recipe_id, "Unknown")) for o in orders]


async def complete_order(
    session: AsyncSession, order_id: int, deduct_stock: bool = False
) -> Optional[dict]:
    """Mark order as delivered, optionally deduct inventory."""
    return await update_status(session, order_id, "delivered", deduct_stock=deduct_stock)


async def cancel_order(session: AsyncSession, order_id: int) -> Optional[dict]:
    """Cancel an order."""
    return await update_status(session, order_id, "cancelled")


async def _deduct_stock(session: AsyncSession, recipe_id: int) -> None:
    """Apply the same one-serving allocation shown in the recipe, rounded once per bottle."""
    lines = await session.scalars(select(RecipeIngredient).where(RecipeIngredient.recipe_id == recipe_id))
    index = await inventory_service.stock_index(session)
    _, remaining = inventory_service.plan_pours(index, list(lines))
    for bottle, ml in remaining.items():
        if bottle.stock_unit != "ml":
            bottle.quantity = ml
            bottle.current_amount_pct = 100 if ml > 0 else 0
            continue
        bottle.remaining_ml = ml
        bottle.current_amount_pct = max(1, min(99, round(100 * ml / bottle.volume_ml))) if ml > 0 else 0


def _order_dict(order: Order, recipe_name: str) -> dict:
    """Serialize an order."""
    return {
        "id": order.id,
        "session_id": order.session_id,
        "recipe_id": order.recipe_id,
        "recipe_name": recipe_name,
        "guest_name": order.guest_name,
        "status": order.status,
        "notes": order.notes,
        "created_at": order.created_at.replace(tzinfo=timezone.utc).isoformat() if order.created_at else None,
        "started_at": order.started_at.replace(tzinfo=timezone.utc).isoformat() if order.started_at else None,
        "completed_at": order.completed_at.replace(tzinfo=timezone.utc).isoformat() if order.completed_at else None,
    }
