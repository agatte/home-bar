"""Curated mocktails recipe source. Loads non-alcoholic recipes from data/mocktails.json."""
import json
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger("home_bar.curated_mocktails")

_DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data" / "mocktails.json"


class CuratedMocktailsService:
    """Loads hand-curated mocktail recipes from a JSON file.

    Implements the same dict contract as CocktailDBService so it can be passed
    to import_recipes() in the import pipeline.
    """

    def __init__(self, json_path: Optional[Path] = None) -> None:
        self._path = Path(json_path) if json_path else _DEFAULT_PATH

    async def get_all_drinks(self) -> list[dict]:
        """Load and return all mocktails in the standard pipeline dict shape."""
        if not self._path.exists():
            logger.warning(f"Curated mocktails file not found: {self._path}")
            return []

        with self._path.open("r", encoding="utf-8") as f:
            payload = json.load(f)

        raw_recipes = payload.get("recipes", [])
        drinks = []
        for raw in raw_recipes:
            drink = self._parse(raw)
            if drink:
                drinks.append(drink)
        logger.info(f"Loaded {len(drinks)} curated mocktails from {self._path}")
        return drinks

    @staticmethod
    def _parse(raw: dict) -> Optional[dict]:
        """Normalize a single curated recipe to the pipeline dict shape."""
        name = (raw.get("name") or "").strip()
        if not name:
            return None

        ingredients = []
        for ing in raw.get("ingredients", []):
            ing_name = (ing.get("name") or "").strip()
            if not ing_name:
                continue
            ingredients.append({
                "name": ing_name,
                "measure": (ing.get("measure") or "").strip(),
            })

        return {
            "id": raw.get("id") or name.lower().replace(" ", "-"),
            "name": name,
            "category": "mocktail",
            "glass_type": raw.get("glass_type"),
            "instructions": (raw.get("instructions") or "").strip(),
            "image_url": raw.get("image_url"),
            "ingredients": ingredients,
            "is_alcoholic": False,
        }
