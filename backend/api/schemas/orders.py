"""Pydantic schemas for orders."""
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, StringConstraints


class OrderCreate(BaseModel):
    """Schema for a guest placing an order."""

    recipe_id: int
    session_id: int | None = None
    guest_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    notes: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    """Schema for host updating order status."""

    status: Literal["making", "ready", "delivered", "cancelled"]
