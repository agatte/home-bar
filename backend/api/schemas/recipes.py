"""Pydantic schemas for recipes."""
from typing import Optional

from pydantic import BaseModel


class RecipeIngredientCreate(BaseModel):
    """Schema for a recipe ingredient line item."""

    ingredient_id: int
    amount: Optional[float] = None
    unit: Optional[str] = None
    original_text: Optional[str] = None
    is_optional: bool = False
    is_garnish: bool = False
    sort_order: int = 0


class RecipeCreate(BaseModel):
    """Schema for creating a new recipe."""

    name: str
    category: str = "classic"
    glass_type: Optional[str] = None
    instructions: str
    notes: Optional[str] = None
    image_url: Optional[str] = None
    color_hex: Optional[str] = None
    source: str = "custom"
    source_id: Optional[str] = None
    ingredients: list[RecipeIngredientCreate] = []


class RecipeUpdate(BaseModel):
    """Schema for updating a recipe."""

    name: Optional[str] = None
    category: Optional[str] = None
    glass_type: Optional[str] = None
    instructions: Optional[str] = None
    notes: Optional[str] = None
    image_url: Optional[str] = None
    color_hex: Optional[str] = None
    is_favorite: Optional[bool] = None
    ingredients: Optional[list[RecipeIngredientCreate]] = None
