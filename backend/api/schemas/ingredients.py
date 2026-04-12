"""Pydantic schemas for ingredients."""
from typing import Optional

from pydantic import BaseModel


class IngredientCreate(BaseModel):
    """Schema for creating a new ingredient."""

    name: str
    category: str = "other"
    parent_id: Optional[int] = None
    description: Optional[str] = None
    strength: Optional[float] = None


class IngredientUpdate(BaseModel):
    """Schema for updating an ingredient."""

    name: Optional[str] = None
    category: Optional[str] = None
    parent_id: Optional[int] = None
    description: Optional[str] = None
    strength: Optional[float] = None
