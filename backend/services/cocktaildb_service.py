"""TheCocktailDB API client with rate limiting and caching."""
import asyncio
import logging
import time
from typing import Optional

import httpx

logger = logging.getLogger("home_bar.cocktaildb")

_FREE_BASE = "https://www.thecocktaildb.com/api/json/v1/1"
_PAID_BASE = "https://www.thecocktaildb.com/api/json/v2"


class CocktailDBService:
    """Rate-limited client for TheCocktailDB API."""

    def __init__(self, api_key: str = "1") -> None:
        self._api_key = api_key
        if api_key == "1":
            self._base_url = _FREE_BASE
        else:
            self._base_url = f"{_PAID_BASE}/{api_key}"
        self._last_request: float = 0.0
        self._cache: dict[str, tuple[float, dict]] = {}
        self._cache_ttl = 600  # 10 minutes

    async def _rate_limit(self) -> None:
        """Enforce 1 request per second for CocktailDB free tier."""
        elapsed = time.time() - self._last_request
        if elapsed < 1.0:
            await asyncio.sleep(1.0 - elapsed)
        self._last_request = time.time()

    async def _get(self, endpoint: str, params: dict | None = None) -> dict | None:
        """Make a rate-limited GET request with caching."""
        cache_key = f"{endpoint}:{params}"
        cached = self._cache.get(cache_key)
        if cached:
            ts, data = cached
            if time.time() - ts < self._cache_ttl:
                return data

        await self._rate_limit()
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(
                    f"{self._base_url}/{endpoint}",
                    params=params,
                )
                resp.raise_for_status()
                data = resp.json()
                self._cache[cache_key] = (time.time(), data)
                return data
        except httpx.HTTPError:
            logger.warning(f"CocktailDB request failed: {endpoint}", exc_info=True)
            return None

    async def search_by_name(self, name: str) -> list[dict]:
        """Search cocktails by name."""
        data = await self._get("search.php", {"s": name})
        return self._parse_drinks(data)

    async def get_by_id(self, drink_id: str) -> dict | None:
        """Look up a single drink by CocktailDB ID."""
        data = await self._get("lookup.php", {"i": drink_id})
        drinks = self._parse_drinks(data)
        return drinks[0] if drinks else None

    async def list_by_letter(self, letter: str) -> list[dict]:
        """List all drinks starting with a letter."""
        data = await self._get("search.php", {"f": letter})
        return self._parse_drinks(data)

    async def get_all_drinks(self) -> list[dict]:
        """Fetch all drinks by iterating a-z."""
        all_drinks = []
        for letter in "abcdefghijklmnopqrstuvwxyz":
            drinks = await self.list_by_letter(letter)
            all_drinks.extend(drinks)
            logger.info(f"Fetched letter '{letter}': {len(drinks)} drinks")
        return all_drinks

    def _parse_drinks(self, data: dict | None) -> list[dict]:
        """Parse CocktailDB response into normalized drink dicts."""
        if not data or not data.get("drinks"):
            return []

        drinks = []
        for raw in data["drinks"]:
            drink = self._parse_single_drink(raw)
            if drink:
                drinks.append(drink)
        return drinks

    @staticmethod
    def _parse_single_drink(raw: dict) -> Optional[dict]:
        """Parse a single CocktailDB drink into our format."""
        name = raw.get("strDrink", "").strip()
        if not name:
            return None

        # Extract ingredients (strIngredient1..15 + strMeasure1..15)
        ingredients = []
        for i in range(1, 16):
            ing_name = (raw.get(f"strIngredient{i}") or "").strip()
            measure = (raw.get(f"strMeasure{i}") or "").strip()
            if not ing_name:
                break
            ingredients.append({
                "name": ing_name,
                "measure": measure,
            })

        # Map glass type
        glass = (raw.get("strGlass") or "").strip().lower()
        glass_map = {
            "cocktail glass": "coupe",
            "old-fashioned glass": "rocks",
            "highball glass": "highball",
            "collins glass": "highball",
            "martini glass": "martini",
            "champagne flute": "flute",
            "shot glass": "shot",
            "whiskey sour glass": "coupe",
            "margarita glass": "margarita",
            "hurricane glass": "hurricane",
            "copper mug": "mug",
            "irish coffee cup": "mug",
            "wine glass": "wine",
            "beer mug": "mug",
            "punch bowl": "punch",
            "mason jar": "mason",
        }
        glass_type = glass_map.get(glass, glass.split(" glass")[0] if glass else None)

        # Map category
        cat_raw = (raw.get("strCategory") or "").strip().lower()
        cat_map = {
            "ordinary drink": "classic",
            "cocktail": "classic",
            "shake": "modern",
            "shot": "shot",
            "punch / party drink": "classic",
            "coffee / tea": "modern",
            "homemade liqueur": "modern",
            "beer": "other",
            "soft drink": "mocktail",
            "other / unknown": "classic",
            "cocoa": "modern",
        }
        category = cat_map.get(cat_raw, "classic")

        return {
            "id": raw.get("idDrink"),
            "name": name,
            "category": category,
            "glass_type": glass_type,
            "instructions": (raw.get("strInstructions") or "").strip(),
            "image_url": raw.get("strDrinkThumb"),
            "ingredients": ingredients,
            "is_alcoholic": (raw.get("strAlcoholic") or "").lower() == "alcoholic",
        }
