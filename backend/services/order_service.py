"""Order queue management — state machine and stock deduction."""
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Bottle, Ingredient, Order, Recipe, RecipeIngredient
from backend.services import home_hub_service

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

    order.status = new_status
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
    """Deduct ~3% from each matching bottle for a recipe's ingredients.

    Matches bottles anywhere in the same ingredient lineage as the recipe
    calls for: the exact ingredient, its descendants (recipe says "Vodka",
    bottle is "Tito's Vodka"), or its ancestors (recipe says "Maker's Mark",
    bottle is a generic "Bourbon"). Descendant match is the common case —
    inventory almost always tags bottles with specific ingredients.
    """
    result = await session.execute(
        select(RecipeIngredient)
        .where(RecipeIngredient.recipe_id == recipe_id)
        .where(RecipeIngredient.is_garnish.is_(False))
        .where(RecipeIngredient.is_optional.is_(False))
    )
    recipe_ings = result.scalars().all()

    all_ing_result = await session.execute(select(Ingredient))
    all_ings = {i.id: i for i in all_ing_result.scalars().all()}

    # Precompute children index so descendant walks are O(descendants), not O(n) per node.
    children: dict[int, list[int]] = {}
    for ing in all_ings.values():
        if ing.parent_id is not None:
            children.setdefault(ing.parent_id, []).append(ing.id)

    for ri in recipe_ings:
        lineage: set[int] = {ri.ingredient_id}

        # Ancestors
        current = all_ings.get(ri.ingredient_id)
        while current and current.parent_id:
            lineage.add(current.parent_id)
            current = all_ings.get(current.parent_id)

        # Descendants (BFS)
        stack = [ri.ingredient_id]
        while stack:
            parent_id = stack.pop()
            for child_id in children.get(parent_id, []):
                if child_id not in lineage:
                    lineage.add(child_id)
                    stack.append(child_id)

        bottle_result = await session.execute(
            select(Bottle)
            .where(Bottle.is_active.is_(True))
            .where(Bottle.ingredient_id.in_(lineage))
            .where(Bottle.current_amount_pct > 0)
            .limit(1)
        )
        bottle = bottle_result.scalars().first()
        if bottle:
            bottle.current_amount_pct = max(0, bottle.current_amount_pct - 3)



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
