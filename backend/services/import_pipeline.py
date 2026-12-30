"""TheCocktailDB import pipeline — normalize, deduplicate, and import."""
import logging
import re
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Ingredient, Recipe, RecipeIngredient
from backend.services.cocktaildb_service import CocktailDBService
from backend.services.ingredient_service import find_or_create

logger = logging.getLogger("home_bar.import")

# Color inference: map ingredient keywords to drink colors
COCKTAIL_COLORS: dict[str, str] = {
    # Spirit-based defaults
    "bourbon": "#c77d2a",
    "whiskey": "#c77d2a",
    "rye whiskey": "#b5722a",
    "scotch": "#d4a050",
    "rum": "#c9913a",
    "dark rum": "#8b4513",
    "light rum": "#f5e6cc",
    "vodka": "#e8e4df",
    "gin": "#d4e8d0",
    "tequila": "#f0e68c",
    "mezcal": "#d4c070",
    "cognac": "#b5651d",
    "brandy": "#b5651d",
    "absinthe": "#7fbd32",
    "champagne": "#f7e7a0",
    "prosecco": "#f7e7a0",
    # Liqueur-based
    "blue curacao": "#1e90ff",
    "midori": "#00cc44",
    "campari": "#cc2222",
    "aperol": "#e86030",
    "kahlua": "#3d1c00",
    "coffee liqueur": "#3d1c00",
    "creme de menthe": "#00cc77",
    "creme de cassis": "#4a0020",
    "chambord": "#6b0030",
    "amaretto": "#c48030",
    "chartreuse": "#7fff00",
    # Juice/mixer-based
    "cranberry juice": "#8b0020",
    "orange juice": "#ff8c00",
    "pineapple juice": "#f0d040",
    "grapefruit juice": "#ff6b6b",
    "lime juice": "#b8d430",
    "lemon juice": "#f0e040",
    "tomato juice": "#cc3030",
    "grenadine": "#cc2040",
    "coconut cream": "#f5f0e8",
    "cream": "#f5f0e8",
    "milk": "#f5f0e8",
    "espresso": "#2d1a0e",
    "coffee": "#3d2010",
    # Category fallbacks
    "classic": "#c77d2a",
    "tiki": "#ff8c00",
    "modern": "#a0a0a0",
    "shot": "#cc2222",
    "mocktail": "#90d060",
}


def infer_cocktail_color(ingredients: list[dict], category: str = "classic") -> str | None:
    """Infer a cocktail's color from its primary ingredients."""
    # Check ingredients in order (first ingredient is usually the base spirit)
    for ing in ingredients:
        name = ing.get("name", "").lower()
        for keyword, color in COCKTAIL_COLORS.items():
            if keyword in name:
                return color

    # Fall back to category
    return COCKTAIL_COLORS.get(category)

# Unicode fraction → decimal mapping
_UNICODE_FRACTIONS: dict[str, float] = {
    "\u00bc": 0.25,   # 1/4
    "\u00bd": 0.5,    # 1/2
    "\u00be": 0.75,   # 3/4
    "\u2153": 0.333,  # 1/3
    "\u2154": 0.667,  # 2/3
    "\u2155": 0.2,    # 1/5
    "\u2156": 0.4,    # 2/5
    "\u2157": 0.6,    # 3/5
    "\u2158": 0.8,    # 4/5
    "\u2159": 0.167,  # 1/6
    "\u215a": 0.833,  # 5/6
    "\u215b": 0.125,  # 1/8
    "\u215c": 0.375,  # 3/8
    "\u215d": 0.625,  # 5/8
    "\u215e": 0.875,  # 7/8
}

# Unit normalization
_UNIT_ALIASES: dict[str, str] = {
    "oz": "oz",
    "ounce": "oz",
    "ounces": "oz",
    "fl oz": "oz",
    "ml": "ml",
    "cl": "cl",
    "dash": "dash",
    "dashes": "dash",
    "drop": "drop",
    "drops": "drop",
    "tsp": "tsp",
    "teaspoon": "tsp",
    "teaspoons": "tsp",
    "tbsp": "tbsp",
    "tablespoon": "tbsp",
    "tablespoons": "tbsp",
    "barspoon": "barspoon",
    "bar spoon": "barspoon",
    "part": "part",
    "parts": "part",
    "jigger": "jigger",
    "jiggers": "jigger",
    "shot": "shot",
    "shots": "shot",
    "cup": "cup",
    "cups": "cup",
    "pint": "pint",
    "splash": "splash",
    "splashes": "splash",
    "slice": "slice",
    "slices": "slice",
    "wedge": "wedge",
    "wedges": "wedge",
    "sprig": "sprig",
    "sprigs": "sprig",
    "leaf": "leaf",
    "leaves": "leaf",
    "piece": "piece",
    "pieces": "piece",
    "twist": "twist",
    "pinch": "pinch",
    "whole": "whole",
}

# Conversion to oz
_TO_OZ: dict[str, float] = {
    "cl": 0.33814,
    "ml": 0.033814,
    "tsp": 0.1667,
    "tbsp": 0.5,
    "jigger": 1.5,
    "shot": 1.5,
    "cup": 8.0,
    "pint": 16.0,
}


def normalize_measurement(raw: str) -> tuple[Optional[float], Optional[str]]:
    """Parse a CocktailDB measurement string into (amount, unit).

    Examples:
        "1 1/2 oz" -> (1.5, "oz")
        "2 dashes" -> (2.0, "dash")
        "1 cl" -> (1.0, "cl")
        "Juice of 1" -> (1.0, "whole")
        "Top with" -> (None, "top")
        "" -> (None, None)
    """
    if not raw:
        return None, None

    text = raw.strip()
    if not text:
        return None, None

    # Handle special phrases
    lower = text.lower()
    if lower.startswith("top") or lower == "fill":
        return None, "top"
    if lower.startswith("rinse"):
        return None, "rinse"
    if "to taste" in lower:
        return None, "to taste"
    if "garnish" in lower:
        return None, "garnish"
    if "juice of" in lower:
        quantity = lower.split("juice of", 1)[1].strip()
        return normalize_measurement(quantity)[0] or 1.0, "whole"

    # Replace unicode fractions
    for char, val in _UNICODE_FRACTIONS.items():
        if char in text:
            # Handle "1½" (digit immediately before fraction)
            match = re.match(r"(\d+)\s*" + re.escape(char), text)
            if match:
                whole = float(match.group(1))
                amount = whole + val
                remaining = text[match.end():].strip()
            else:
                amount = val
                remaining = text.replace(char, "").strip()
            unit = _extract_unit(remaining)
            return amount, unit

    # Parse "1 1/2 oz", "2.5 oz", "1/2 oz"
    # Pattern: optional whole number (followed by space, so we don't eat the
    # numerator of a bare fraction like "1/2"), optional fraction, optional unit.
    match = re.match(
        r"(\d+(?=\s))?\s*(\d+/\d+)?\s*(.+)?",
        text.strip(),
    )
    if not match:
        return None, None

    whole_str, frac_str, remainder = match.groups()

    amount = None
    if whole_str:
        amount = float(whole_str)
    if frac_str:
        num, den = frac_str.split("/")
        frac_val = float(num) / float(den)
        amount = (amount or 0) + frac_val

    # If we got an amount but whole_str was the only match and remainder
    # could contain a decimal
    if amount is None and remainder:
        dec_match = re.match(r"(\d+\.?\d*)\s*(.*)", remainder)
        if dec_match:
            amount = float(dec_match.group(1))
            remainder = dec_match.group(2)

    unit = _extract_unit(remainder or "")

    return amount, unit


def imported_garnish(ingredient, unit, text, instructions):
    """Classify the use in this recipe, not just the catalogue shelf."""
    text = text.casefold()
    if unit == "garnish" or "garnish" in text:
        return True
    if "juice of" in text:
        return False
    name = ingredient.name.casefold().removeprefix("fresh ").removesuffix(" sprig")
    if name in {"mint", "basil", "rosemary", "sage", "thyme", "cilantro"}:
        if unit == "leaf" or "leaves" in text:
            return False
        if unit != "sprig" and any(word in instructions.casefold() for word in ("muddle", "blend", "crush", "press")):
            return False
    if unit in {"slice", "wedge", "piece"} and "muddle" in instructions.casefold():
        if name in instructions.casefold().split("garnish")[0]:
            return False
    return ingredient.category == "garnish" or unit in ("twist", "slice", "wedge", "sprig", "leaf")


def _extract_unit(text: str) -> Optional[str]:
    """Extract and normalize a unit from remaining text."""
    if not text:
        return None

    # Clean up
    text = text.strip().lower()
    text = re.sub(r"[()]", "", text)
    text = text.strip()

    if not text:
        return None

    # Try direct alias match
    for alias, normalized in _UNIT_ALIASES.items():
        if text == alias or text.startswith(alias + " ") or text.startswith(alias + ","):
            return normalized

    # Try first word
    first_word = text.split()[0].rstrip(".,;")
    if first_word in _UNIT_ALIASES:
        return _UNIT_ALIASES[first_word]

    # Some CocktailDB measures are just descriptive
    if text in ("fresh", "frozen", "crushed", "chilled"):
        return None

    return text if len(text) < 20 else None


# Known ingredient name normalizations (CocktailDB inconsistencies)
_INGREDIENT_ALIASES: dict[str, str] = {
    "lemon juice": "Lemon Juice",
    "lime juice": "Lime Juice",
    "orange juice": "Orange Juice",
    "grapefruit juice": "Grapefruit Juice",
    "pineapple juice": "Pineapple Juice",
    "cranberry juice": "Cranberry Juice",
    "tomato juice": "Tomato Juice",
    "apple juice": "Apple Juice",
    "simple syrup": "Simple Syrup",
    "sugar syrup": "Simple Syrup",
    "syrup": "Simple Syrup",
    "grenadine": "Grenadine",
    "angostura bitters": "Angostura Bitters",
    "bitters": "Angostura Bitters",
    "aromatic bitters": "Angostura Bitters",
    "orange bitters": "Orange Bitters",
    "peychaud's bitters": "Peychaud's Bitters",
    "peychauds bitters": "Peychaud's Bitters",
    "triple sec": "Triple Sec",
    "cointreau": "Cointreau",
    "grand marnier": "Grand Marnier",
    "kahlua": "Kahlua",
    "kahlúa": "Kahlua",
    "baileys irish cream": "Baileys",
    "baileys": "Baileys",
    "amaretto": "Amaretto",
    "disaronno": "Disaronno",
    "campari": "Campari",
    "aperol": "Aperol",
    "dry vermouth": "Dry Vermouth",
    "sweet vermouth": "Sweet Vermouth",
    "vermouth": "Dry Vermouth",
    "soda water": "Soda Water",
    "club soda": "Club Soda",
    "tonic water": "Tonic Water",
    "ginger beer": "Ginger Beer",
    "ginger ale": "Ginger Ale",
    "coca-cola": "Cola",
    "cola": "Cola",
    "coke": "Cola",
    "sprite": "Lemon-Lime Soda",
    "7-up": "Lemon-Lime Soda",
    "champagne": "Champagne",
    "prosecco": "Prosecco",
    "cream": "Cream",
    "heavy cream": "Cream",
    "light cream": "Half and Half",
    "half-and-half": "Half and Half",
    "milk": "Milk",
    "egg white": "Egg White",
    "egg yolk": "Whole Egg",
    "egg": "Whole Egg",
    "coffee": "Coffee",
    "espresso": "Espresso",
    "hot water": "Hot Water",
    "water": "Water",
    "cold water": "Cold Water",
    "ice": "Ice",
    "sugar": "Sugar",
    "powdered sugar": "Sugar",
    "superfine sugar": "Sugar",
    "brown sugar": "Brown Sugar",
    "honey": "Honey",
    "salt": "Salt",
    "tabasco sauce": "Tabasco",
    "worcestershire sauce": "Worcestershire Sauce",
    "151 proof rum": "Overproof Rum",
    "bacardi 151": "Overproof Rum",
    "rum": "Rum",
    "light rum": "Light Rum",
    "white rum": "Light Rum",
    "dark rum": "Dark Rum",
    "gold rum": "Gold Rum",
    "aged rum": "Aged Rum",
    "spiced rum": "Spiced Rum",
    "coconut rum": "Coconut Rum",
    "malibu rum": "Malibu",
    "malibu": "Malibu",
    "vodka": "Vodka",
    "absolut vodka": "Vodka",
    "gin": "Gin",
    "dry gin": "London Dry Gin",
    "sloe gin": "Sloe Gin",
    "tequila": "Tequila",
    "blanco tequila": "Blanco Tequila",
    "reposado tequila": "Reposado Tequila",
    "mezcal": "Mezcal",
    "bourbon": "Bourbon",
    "bourbon whiskey": "Bourbon",
    "scotch": "Scotch",
    "scotch whisky": "Scotch",
    "blended scotch": "Blended Scotch",
    "whiskey": "Whiskey",
    "whisky": "Whiskey",
    "irish whiskey": "Irish Whiskey",
    "rye whiskey": "Rye Whiskey",
    "canadian whisky": "Canadian Whisky",
    "cognac": "Cognac",
    "brandy": "Brandy",
    "pisco": "Pisco",
    "absinthe": "Absinthe",
    "cachaca": "Cachaca",
    "cachaça": "Cachaca",
    "blue curacao": "Blue Curacao",
    "curacao": "Curacao",
    "maraschino liqueur": "Maraschino Liqueur",
    "luxardo maraschino": "Maraschino Liqueur",
    "midori melon liqueur": "Midori",
    "midori": "Midori",
    "chambord raspberry liqueur": "Chambord",
    "chambord": "Chambord",
    "peach schnapps": "Peach Schnapps",
    "creme de menthe": "Creme de Menthe",
    "green creme de menthe": "Creme de Menthe Green",
    "white creme de menthe": "Creme de Menthe White",
    "creme de cacao": "Creme de Cacao",
    "dark creme de cacao": "Creme de Cacao Dark",
    "white creme de cacao": "Creme de Cacao White",
    "creme de cassis": "Creme de Cassis",
    "creme de violette": "Creme de Violette",
    "creme de banana": "Creme de Banana",
    "drambuie": "Drambuie",
    "sambuca": "Sambuca",
    "galliano": "Galliano",
    "frangelico": "Frangelico",
    "chartreuse": "Chartreuse Green",
    "green chartreuse": "Chartreuse Green",
    "yellow chartreuse": "Chartreuse Yellow",
    "benedictine": "Benedictine",
    "st-germain": "St-Germain",
    "elderflower liqueur": "St-Germain",
    "jagermeister": "Jagermeister",
    "jägermeister": "Jagermeister",
    "limoncello": "Limoncello",
    "port": "Port",
    "sherry": "Sherry",
    "lillet blanc": "Lillet Blanc",
    "lillet": "Lillet Blanc",
    "orgeat syrup": "Orgeat",
    "orgeat": "Orgeat",
    "falernum": "Falernum",
    "coconut cream": "Coconut Cream",
    "cream of coconut": "Coconut Cream",
    "coconut milk": "Coconut Milk",
    "fernet-branca": "Fernet-Branca",
    "fernet branca": "Fernet-Branca",
    "cynar": "Cynar",
}


async def deduplicate_ingredient(
    session: AsyncSession, raw_name: str
) -> Ingredient:
    """Find or create a normalized ingredient from a raw CocktailDB name."""
    clean = raw_name.strip()
    lower = clean.lower()

    # Check alias map first
    normalized_name = _INGREDIENT_ALIASES.get(lower, clean)

    # Look up in DB (case-insensitive)
    result = await session.execute(
        select(Ingredient)
        .where(func.lower(Ingredient.name) == normalized_name.lower())
    )
    existing = result.scalars().first()
    if existing:
        return existing

    # Determine category from the name
    category = _guess_category(lower)

    # Create under appropriate parent if possible
    parent_id = await _find_parent(session, normalized_name, category)

    return await find_or_create(session, normalized_name, category, parent_id)


def _guess_category(lower_name: str) -> str:
    """Guess ingredient category from its name."""
    if any(w in lower_name for w in ["juice", "lemon", "lime", "orange", "grapefruit"]):
        return "juice"
    if any(w in lower_name for w in ["syrup", "grenadine", "orgeat", "falernum", "honey syrup"]):
        return "syrup"
    if any(w in lower_name for w in ["bitters"]):
        return "bitters"
    if any(w in lower_name for w in ["garnish", "wheel", "twist", "wedge", "slice", "sprig", "cherry", "olive", "peel", "mint"]):
        return "garnish"
    if any(w in lower_name for w in ["soda", "tonic", "ginger", "cola", "cream", "milk", "egg", "coffee", "water", "tea"]):
        return "mixer"
    if any(w in lower_name for w in ["liqueur", "creme de", "schnapps", "amaretto"]):
        return "liqueur"
    return "other"


async def _find_parent(
    session: AsyncSession, name: str, category: str
) -> Optional[int]:
    """Try to find an appropriate parent node for a new ingredient."""
    # Look for a root category node
    category_roots = {
        "spirit": "Spirits",
        "liqueur": "Liqueurs",
        "bitters": "Bitters",
        "syrup": "Syrups",
        "juice": "Juices",
        "mixer": "Mixers",
        "garnish": "Garnishes",
        "other": "Condiments",
    }
    root_name = category_roots.get(category)
    if root_name:
        result = await session.execute(
            select(Ingredient)
            .where(Ingredient.name == root_name)
            .where(Ingredient.parent_id.is_(None))
        )
        root = result.scalars().first()
        if root:
            return root.id
    return None


def _make_slug(name: str) -> str:
    """Generate a URL-safe slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "recipe"


async def import_recipes(
    service,
    session: AsyncSession,
    source_name: str = "cocktaildb",
) -> dict:
    """Full import pipeline: fetch all drinks from a source, normalize, import.

    The service must expose ``get_all_drinks()`` returning a list of drink dicts
    in the shape produced by ``CocktailDBService._parse_single_drink`` (id, name,
    category, glass_type, instructions, image_url, ingredients[], is_alcoholic).

    Returns stats dict with imported, skipped, errors counts.
    """
    stats = {"imported": 0, "skipped": 0, "errors": 0, "total_fetched": 0}

    logger.info(f"Starting recipe import from source '{source_name}'...")
    drinks = await service.get_all_drinks()
    stats["total_fetched"] = len(drinks)
    logger.info(f"Fetched {len(drinks)} drinks from {source_name}")

    for drink in drinks:
        try:
            # Skip if already imported (per-source via source_id)
            existing = await session.execute(
                select(Recipe)
                .where(Recipe.source == source_name)
                .where(Recipe.source_id == drink["id"])
            )
            if existing.scalars().first():
                stats["skipped"] += 1
                continue

            # Check name uniqueness across all sources
            name_check = await session.execute(
                select(Recipe).where(func.lower(Recipe.name) == drink["name"].lower())
            )
            if name_check.scalars().first():
                stats["skipped"] += 1
                continue

            # Create recipe
            slug = _make_slug(drink["name"])
            slug_check = await session.execute(
                select(Recipe).where(Recipe.slug == slug)
            )
            if slug_check.scalars().first():
                slug = f"{slug}-{drink['id']}"

            if not drink.get("is_alcoholic", True):
                category = "mocktail"
            else:
                category = drink.get("category", "classic")

            color_hex = infer_cocktail_color(
                drink.get("ingredients", []), category
            )

            recipe = Recipe(
                name=drink["name"],
                slug=slug,
                category=category,
                glass_type=drink.get("glass_type"),
                instructions=drink.get("instructions", ""),
                image_url=drink.get("image_url"),
                color_hex=color_hex,
                source=source_name,
                source_id=drink["id"],
            )
            session.add(recipe)
            await session.flush()

            # Process ingredients
            for idx, ing_data in enumerate(drink.get("ingredients", [])):
                ing_name = ing_data["name"]
                measure = ing_data.get("measure", "")

                # Deduplicate and map ingredient
                ingredient = await deduplicate_ingredient(session, ing_name)

                # Normalize measurement
                amount, unit = normalize_measurement(measure)

                is_garnish = imported_garnish(ingredient, unit, measure, recipe.instructions)

                session.add(RecipeIngredient(
                    recipe_id=recipe.id,
                    ingredient_id=ingredient.id,
                    amount=amount,
                    unit=unit,
                    original_text=f"{measure} {ing_name}".strip() if measure else ing_name,
                    is_optional=False,
                    is_garnish=is_garnish,
                    sort_order=idx,
                ))

            await session.commit()
            stats["imported"] += 1

        except Exception:
            logger.error(f"Error importing '{drink.get('name')}'", exc_info=True)
            await session.rollback()
            stats["errors"] += 1

    logger.info(
        f"Import complete ({source_name}): {stats['imported']} imported, "
        f"{stats['skipped']} skipped, {stats['errors']} errors"
    )
    return stats


async def import_from_cocktaildb(
    service: CocktailDBService,
    session: AsyncSession,
) -> dict:
    """Backwards-compatible wrapper. Imports from TheCocktailDB."""
    return await import_recipes(service, session, source_name="cocktaildb")
