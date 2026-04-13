"""Pydantic schemas for orders."""
from typing import Literal, Optional

from pydantic import BaseModel


class OrderCreate(BaseModel):
    """Schema for a guest placing an order."""

    recipe_id: int
    guest_name: str
    notes: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    """Schema for host updating order status."""

    status: Literal["making", "ready", "delivered", "cancelled"]
