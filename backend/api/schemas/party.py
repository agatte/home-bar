"""Pydantic schemas for party mode."""
from typing import Optional

from pydantic import BaseModel


class PartyActivate(BaseModel):
    """Schema for activating party mode."""

    name: Optional[str] = None
    menu_recipe_ids: Optional[list[int]] = None


class VenmoUpdate(BaseModel):
    """Schema for updating Venmo username."""

    username: str
