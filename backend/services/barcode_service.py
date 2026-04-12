"""Open Food Facts barcode lookup for quick bottle entry."""
import logging
import time
from typing import Optional

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Ingredient

logger = logging.getLogger("home_bar.barcode")

_OPEN_FOOD_FACTS_URL = "https://world.openfoodfacts.net/api/v2/product"
_CACHE_TTL = 600  # 10 minutes

# Map Open Food Facts category tags to our ingredient categories
_CATEGORY_HINTS: dict[str, str] = {
    "whisky": "Whiskey",
    "whiskey": "Whiskey",
    "bourbon": "Bourbon",
    "scotch": "Scotch",
    "vodka": "Vodka",
    "gin": "Gin",
    "rum": "Rum",
    "tequila": "Tequila",
    "mezcal": "Mezcal",
    "brandy": "Brandy",
    "cognac": "Cognac",
    "liqueur": "Liqueurs",
    "vermouth": "Wines & Fortified",
    "bitters": "Bitters",
    "beer": "Mixers",
    "wine": "Wines & Fortified",
}


class BarcodeService:
    """Looks up bottle info from a UPC/EAN barcode via Open Food Facts."""

    def __init__(self) -> None:
        self._cache: dict[str, tuple[float, dict | None]] = {}

    async def lookup(
        self,
        barcode: str,
        session: AsyncSession | None = None,
    ) -> Optional[dict]:
        """Look up a barcode and return prefilled bottle fields.

        Returns dict with: name, brand, volume_ml, suggested_ingredient_id, barcode
        or None if product not found.
        """
        # Check cache
        cached = self._cache.get(barcode)
        if cached:
            ts, data = cached
            if time.time() - ts < _CACHE_TTL:
                return data

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    f"{_OPEN_FOOD_FACTS_URL}/{barcode}",
                    params={"fields": "product_name,brands,quantity,categories_tags"},
                )
                if resp.status_code != 200:
                    self._cache[barcode] = (time.time(), None)
                    return None

                data = resp.json()
                if data.get("status") != 1:
                    self._cache[barcode] = (time.time(), None)
                    return None

                product = data.get("product", {})
                result = self._parse_product(product, barcode)

                # Try to match to ingredient hierarchy
                if session and result:
                    result["suggested_ingredient_id"] = await self._match_ingredient(
                        session, product
                    )

                self._cache[barcode] = (time.time(), result)
                return result

        except httpx.HTTPError:
            logger.warning(f"Barcode lookup failed for {barcode}", exc_info=True)
            return None

    def _parse_product(self, product: dict, barcode: str) -> dict | None:
        """Extract bottle fields from Open Food Facts product data."""
        name = product.get("product_name", "").strip()
        if not name:
            return None

        brand = product.get("brands", "").strip() or None
        volume_ml = self._parse_volume(product.get("quantity", ""))

        return {
            "name": name,
            "brand": brand,
            "volume_ml": volume_ml,
            "barcode": barcode,
            "suggested_ingredient_id": None,
        }

    @staticmethod
    def _parse_volume(quantity: str) -> int:
        """Parse volume from Open Food Facts quantity field (e.g., '750 ml')."""
        if not quantity:
            return 750  # Default

        q = quantity.lower().strip()
        # Try ml
        for suffix in ["ml", " ml"]:
            if suffix in q:
                try:
                    return int(float(q.replace(suffix, "").strip()))
                except ValueError:
                    pass
        # Try cl
        for suffix in ["cl", " cl"]:
            if suffix in q:
                try:
                    return int(float(q.replace(suffix, "").strip()) * 10)
                except ValueError:
                    pass
        # Try L
        for suffix in ["l", " l"]:
            if q.endswith(suffix):
                try:
                    return int(float(q.replace(suffix, "").strip()) * 1000)
                except ValueError:
                    pass
        return 750

    @staticmethod
    async def _match_ingredient(session: AsyncSession, product: dict) -> int | None:
        """Try to match product categories to an ingredient in our hierarchy."""
        categories = product.get("categories_tags", [])
        for tag in categories:
            # Tags look like "en:whisky", "en:bourbon-whiskey"
            clean = tag.split(":")[-1].replace("-", " ").lower()
            for hint, ingredient_name in _CATEGORY_HINTS.items():
                if hint in clean:
                    result = await session.execute(
                        select(Ingredient)
                        .where(func.lower(Ingredient.name) == ingredient_name.lower())
                        .limit(1)
                    )
                    ing = result.scalars().first()
                    if ing:
                        return ing.id
        return None
