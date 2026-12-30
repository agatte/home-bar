"""Pydantic schemas for bottles."""
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field

Unit = Literal["ml", "count", "g", "on_hand"]


class BottleCreate(BaseModel):
    """Schema for creating a new bottle."""

    name: str
    ingredient_id: int
    brand: Optional[str] = None
    stock_unit: Unit = "ml"
    quantity: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    volume_ml: int = Field(default=750, gt=0)
    current_amount_pct: int = Field(default=100, ge=0, le=100)
    cost: Optional[float] = None
    purchase_date: Optional[date] = None
    barcode: Optional[str] = None
    notes: Optional[str] = None
    low_stock_threshold: int = Field(default=20, ge=0, le=100)


class BottleUpdate(BaseModel):
    """Schema for updating a bottle."""

    name: Optional[str] = None
    ingredient_id: Optional[int] = None
    brand: Optional[str] = None
    stock_unit: Unit | None = None
    quantity: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    volume_ml: Optional[int] = Field(default=None, gt=0)
    current_amount_pct: Optional[int] = Field(default=None, ge=0, le=100)
    cost: Optional[float] = None
    purchase_date: Optional[date] = None
    barcode: Optional[str] = None
    notes: Optional[str] = None
    low_stock_threshold: Optional[int] = Field(default=None, ge=0, le=100)


class StockAdjust(BaseModel):
    """Schema for quick stock adjustment."""

    amount_pct: Optional[int] = Field(default=None, ge=0, le=100)
    delta_pct: Optional[int] = None
