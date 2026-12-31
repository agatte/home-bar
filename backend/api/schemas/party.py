"""Pydantic schemas for party mode."""
from typing import Optional

from pydantic import BaseModel, Field, model_validator


class PlannedDrink(BaseModel):
    id: int = Field(gt=0)
    servings: int | None = Field(default=None, ge=1, le=10000)


class PartyPlan(BaseModel):
    version: int = Field(default=0, ge=0)
    name: str = Field(default="", max_length=80)
    guests: int = Field(ge=1, le=500)
    estimate: bool = True  # Existing saved plans used guest estimates.
    rounds: int = Field(default=2, ge=1, le=20)
    drinks: list[PlannedDrink] = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def unique_drinks(self):
        if len({d.id for d in self.drinks}) != len(self.drinks):
            raise ValueError("Choose each drink only once.")
        return self


class PartyActivate(BaseModel):
    """Schema for activating party mode."""

    name: Optional[str] = None
    menu_recipe_ids: Optional[list[int]] = None


class VenmoUpdate(BaseModel):
    """Schema for updating Venmo username."""

    username: str
