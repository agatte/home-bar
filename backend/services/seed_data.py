"""Seed data for the ingredient hierarchy (~250 base ingredients)."""
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Ingredient, IngredientSubstitution

logger = logging.getLogger("home_bar.seed")

# Tree structure: (name, category, strength, children)
# Children follow the same pattern recursively.
SEED_INGREDIENTS: list[dict] = [
    {
        "name": "Spirits",
        "category": "spirit",
        "children": [
            {
                "name": "Whiskey",
                "category": "spirit",
                "strength": 40.0,
                "children": [
                    {"name": "Bourbon", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Maker's Mark", "category": "spirit", "strength": 45.0},
                        {"name": "Buffalo Trace", "category": "spirit", "strength": 45.0},
                        {"name": "Woodford Reserve", "category": "spirit", "strength": 43.2},
                        {"name": "Wild Turkey 101", "category": "spirit", "strength": 50.5},
                        {"name": "Bulleit Bourbon", "category": "spirit", "strength": 45.0},
                        {"name": "Four Roses", "category": "spirit", "strength": 40.0},
                        {"name": "Knob Creek", "category": "spirit", "strength": 50.0},
                    ]},
                    {"name": "Rye Whiskey", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Rittenhouse Rye", "category": "spirit", "strength": 50.0},
                        {"name": "Bulleit Rye", "category": "spirit", "strength": 45.0},
                        {"name": "Sazerac Rye", "category": "spirit", "strength": 45.0},
                    ]},
                    {"name": "Scotch", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Blended Scotch", "category": "spirit", "strength": 40.0},
                        {"name": "Single Malt Scotch", "category": "spirit", "strength": 43.0},
                        {"name": "Islay Scotch", "category": "spirit", "strength": 43.0},
                    ]},
                    {"name": "Irish Whiskey", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Jameson", "category": "spirit", "strength": 40.0},
                    ]},
                    {"name": "Tennessee Whiskey", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Jack Daniel's", "category": "spirit", "strength": 40.0},
                    ]},
                    {"name": "Canadian Whisky", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Crown Royal", "category": "spirit", "strength": 40.0},
                    ]},
                ],
            },
            {
                "name": "Vodka",
                "category": "spirit",
                "strength": 40.0,
                "children": [
                    {"name": "Tito's Vodka", "category": "spirit", "strength": 40.0},
                    {"name": "Absolut Vodka", "category": "spirit", "strength": 40.0},
                    {"name": "Grey Goose", "category": "spirit", "strength": 40.0},
                    {"name": "Ketel One", "category": "spirit", "strength": 40.0},
                    {"name": "Flavored Vodka", "category": "spirit", "strength": 35.0, "children": [
                        {"name": "Citrus Vodka", "category": "spirit", "strength": 35.0},
                        {"name": "Vanilla Vodka", "category": "spirit", "strength": 35.0},
                        {"name": "Raspberry Vodka", "category": "spirit", "strength": 35.0},
                        {"name": "Peach Vodka", "category": "spirit", "strength": 35.0},
                    ]},
                ],
            },
            {
                "name": "Gin",
                "category": "spirit",
                "strength": 40.0,
                "children": [
                    {"name": "London Dry Gin", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Tanqueray", "category": "spirit", "strength": 47.3},
                        {"name": "Beefeater", "category": "spirit", "strength": 40.0},
                        {"name": "Bombay Sapphire", "category": "spirit", "strength": 40.0},
                    ]},
                    {"name": "Old Tom Gin", "category": "spirit", "strength": 40.0},
                    {"name": "Plymouth Gin", "category": "spirit", "strength": 41.2},
                    {"name": "Hendrick's Gin", "category": "spirit", "strength": 41.4},
                    {"name": "Sloe Gin", "category": "spirit", "strength": 25.0},
                ],
            },
            {
                "name": "Rum",
                "category": "spirit",
                "strength": 40.0,
                "children": [
                    {"name": "Light Rum", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Bacardi Superior", "category": "spirit", "strength": 40.0},
                        {"name": "Havana Club Blanco", "category": "spirit", "strength": 40.0},
                    ]},
                    {"name": "Gold Rum", "category": "spirit", "strength": 40.0},
                    {"name": "Dark Rum", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Gosling's Black Seal", "category": "spirit", "strength": 40.0},
                        {"name": "Myers's Dark Rum", "category": "spirit", "strength": 40.0},
                    ]},
                    {"name": "Aged Rum", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Appleton Estate", "category": "spirit", "strength": 40.0},
                        {"name": "Mount Gay", "category": "spirit", "strength": 40.0},
                    ]},
                    {"name": "Spiced Rum", "category": "spirit", "strength": 35.0, "children": [
                        {"name": "Captain Morgan", "category": "spirit", "strength": 35.0},
                        {"name": "Kraken Black Spiced", "category": "spirit", "strength": 47.0},
                    ]},
                    {"name": "Overproof Rum", "category": "spirit", "strength": 63.0, "children": [
                        {"name": "Wray & Nephew", "category": "spirit", "strength": 63.0},
                        {"name": "Bacardi 151", "category": "spirit", "strength": 75.5},
                    ]},
                    {"name": "Coconut Rum", "category": "spirit", "strength": 21.0, "children": [
                        {"name": "Malibu", "category": "spirit", "strength": 21.0},
                    ]},
                ],
            },
            {
                "name": "Tequila",
                "category": "spirit",
                "strength": 40.0,
                "children": [
                    {"name": "Blanco Tequila", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Espolon Blanco", "category": "spirit", "strength": 40.0},
                        {"name": "Casamigos Blanco", "category": "spirit", "strength": 40.0},
                    ]},
                    {"name": "Reposado Tequila", "category": "spirit", "strength": 40.0},
                    {"name": "Anejo Tequila", "category": "spirit", "strength": 40.0},
                    {"name": "Mezcal", "category": "spirit", "strength": 42.0, "children": [
                        {"name": "Del Maguey Vida", "category": "spirit", "strength": 42.0},
                    ]},
                ],
            },
            {
                "name": "Brandy",
                "category": "spirit",
                "strength": 40.0,
                "children": [
                    {"name": "Cognac", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Hennessy VS", "category": "spirit", "strength": 40.0},
                        {"name": "Remy Martin VSOP", "category": "spirit", "strength": 40.0},
                    ]},
                    {"name": "Armagnac", "category": "spirit", "strength": 40.0},
                    {"name": "Pisco", "category": "spirit", "strength": 42.0},
                    {"name": "Apple Brandy", "category": "spirit", "strength": 40.0, "children": [
                        {"name": "Calvados", "category": "spirit", "strength": 40.0},
                        {"name": "Laird's Applejack", "category": "spirit", "strength": 40.0},
                    ]},
                ],
            },
            {
                "name": "Absinthe",
                "category": "spirit",
                "strength": 55.0,
            },
            {
                "name": "Aquavit",
                "category": "spirit",
                "strength": 40.0,
            },
            {
                "name": "Sake",
                "category": "spirit",
                "strength": 15.0,
            },
            {
                "name": "Cachaca",
                "category": "spirit",
                "strength": 40.0,
            },
        ],
    },
    {
        "name": "Liqueurs",
        "category": "liqueur",
        "children": [
            {
                "name": "Orange Liqueur",
                "category": "liqueur",
                "strength": 30.0,
                "children": [
                    {"name": "Triple Sec", "category": "liqueur", "strength": 20.0},
                    {"name": "Cointreau", "category": "liqueur", "strength": 40.0},
                    {"name": "Grand Marnier", "category": "liqueur", "strength": 40.0},
                    {"name": "Curacao", "category": "liqueur", "strength": 25.0, "children": [
                        {"name": "Blue Curacao", "category": "liqueur", "strength": 25.0},
                    ]},
                ],
            },
            {
                "name": "Bitter Liqueur",
                "category": "liqueur",
                "strength": 25.0,
                "children": [
                    {"name": "Campari", "category": "liqueur", "strength": 25.0},
                    {"name": "Aperol", "category": "liqueur", "strength": 11.0},
                    {"name": "Fernet-Branca", "category": "liqueur", "strength": 39.0},
                    {"name": "Cynar", "category": "liqueur", "strength": 16.5},
                ],
            },
            {
                "name": "Herbal Liqueur",
                "category": "liqueur",
                "strength": 30.0,
                "children": [
                    {"name": "Chartreuse Green", "category": "liqueur", "strength": 55.0},
                    {"name": "Chartreuse Yellow", "category": "liqueur", "strength": 40.0},
                    {"name": "Benedictine", "category": "liqueur", "strength": 40.0},
                    {"name": "Jagermeister", "category": "liqueur", "strength": 35.0},
                    {"name": "St-Germain", "category": "liqueur", "strength": 20.0},
                    {"name": "Galliano", "category": "liqueur", "strength": 42.3},
                ],
            },
            {
                "name": "Coffee Liqueur",
                "category": "liqueur",
                "strength": 20.0,
                "children": [
                    {"name": "Kahlua", "category": "liqueur", "strength": 20.0},
                    {"name": "Mr. Black", "category": "liqueur", "strength": 25.0},
                ],
            },
            {
                "name": "Cream Liqueur",
                "category": "liqueur",
                "strength": 17.0,
                "children": [
                    {"name": "Baileys", "category": "liqueur", "strength": 17.0},
                    {"name": "RumChata", "category": "liqueur", "strength": 13.75},
                ],
            },
            {
                "name": "Nut Liqueur",
                "category": "liqueur",
                "strength": 24.0,
                "children": [
                    {"name": "Amaretto", "category": "liqueur", "strength": 24.0, "children": [
                        {"name": "Disaronno", "category": "liqueur", "strength": 28.0},
                    ]},
                    {"name": "Frangelico", "category": "liqueur", "strength": 20.0},
                ],
            },
            {
                "name": "Fruit Liqueur",
                "category": "liqueur",
                "strength": 20.0,
                "children": [
                    {"name": "Chambord", "category": "liqueur", "strength": 16.5},
                    {"name": "Midori", "category": "liqueur", "strength": 20.0},
                    {"name": "Limoncello", "category": "liqueur", "strength": 28.0},
                    {"name": "Maraschino Liqueur", "category": "liqueur", "strength": 32.0, "children": [
                        {"name": "Luxardo Maraschino", "category": "liqueur", "strength": 32.0},
                    ]},
                    {"name": "Creme de Cassis", "category": "liqueur", "strength": 20.0},
                    {"name": "Creme de Mure", "category": "liqueur", "strength": 16.0},
                    {"name": "Peach Schnapps", "category": "liqueur", "strength": 20.0},
                ],
            },
            {
                "name": "Creme Liqueur",
                "category": "liqueur",
                "strength": 25.0,
                "children": [
                    {"name": "Creme de Cacao", "category": "liqueur", "strength": 25.0, "children": [
                        {"name": "Creme de Cacao White", "category": "liqueur", "strength": 25.0},
                        {"name": "Creme de Cacao Dark", "category": "liqueur", "strength": 25.0},
                    ]},
                    {"name": "Creme de Menthe", "category": "liqueur", "strength": 25.0, "children": [
                        {"name": "Creme de Menthe Green", "category": "liqueur", "strength": 25.0},
                        {"name": "Creme de Menthe White", "category": "liqueur", "strength": 25.0},
                    ]},
                    {"name": "Creme de Violette", "category": "liqueur", "strength": 20.0},
                    {"name": "Creme de Banana", "category": "liqueur", "strength": 25.0},
                ],
            },
            {"name": "Drambuie", "category": "liqueur", "strength": 40.0},
            {"name": "Sambuca", "category": "liqueur", "strength": 38.0},
        ],
    },
    {
        "name": "Wines & Fortified",
        "category": "other",
        "children": [
            {"name": "Dry Vermouth", "category": "other", "strength": 18.0},
            {"name": "Sweet Vermouth", "category": "other", "strength": 16.0},
            {"name": "Prosecco", "category": "other", "strength": 11.0},
            {"name": "Champagne", "category": "other", "strength": 12.0},
            {"name": "White Wine", "category": "other", "strength": 12.0},
            {"name": "Red Wine", "category": "other", "strength": 13.5},
            {"name": "Port", "category": "other", "strength": 20.0},
            {"name": "Sherry", "category": "other", "strength": 17.0},
            {"name": "Lillet Blanc", "category": "other", "strength": 17.0},
        ],
    },
    {
        "name": "Bitters",
        "category": "bitters",
        "children": [
            {"name": "Angostura Bitters", "category": "bitters", "strength": 44.7},
            {"name": "Peychaud's Bitters", "category": "bitters", "strength": 35.0},
            {"name": "Orange Bitters", "category": "bitters", "strength": 28.0},
            {"name": "Chocolate Bitters", "category": "bitters", "strength": 44.0},
            {"name": "Celery Bitters", "category": "bitters", "strength": 44.0},
            {"name": "Aromatic Bitters", "category": "bitters", "strength": 44.7},
        ],
    },
    {
        "name": "Syrups",
        "category": "syrup",
        "children": [
            {"name": "Simple Syrup", "category": "syrup"},
            {"name": "Rich Simple Syrup", "category": "syrup"},
            {"name": "Demerara Syrup", "category": "syrup"},
            {"name": "Honey Syrup", "category": "syrup"},
            {"name": "Agave Syrup", "category": "syrup"},
            {"name": "Grenadine", "category": "syrup"},
            {"name": "Orgeat", "category": "syrup"},
            {"name": "Maple Syrup", "category": "syrup"},
            {"name": "Falernum", "category": "syrup"},
            {"name": "Cinnamon Syrup", "category": "syrup"},
            {"name": "Ginger Syrup", "category": "syrup"},
            {"name": "Vanilla Syrup", "category": "syrup"},
            {"name": "Raspberry Syrup", "category": "syrup"},
            {"name": "Passion Fruit Syrup", "category": "syrup"},
        ],
    },
    {
        "name": "Juices",
        "category": "juice",
        "children": [
            {"name": "Lemon Juice", "category": "juice"},
            {"name": "Lime Juice", "category": "juice"},
            {"name": "Orange Juice", "category": "juice"},
            {"name": "Grapefruit Juice", "category": "juice"},
            {"name": "Pineapple Juice", "category": "juice"},
            {"name": "Cranberry Juice", "category": "juice"},
            {"name": "Tomato Juice", "category": "juice"},
            {"name": "Apple Juice", "category": "juice"},
            {"name": "Pomegranate Juice", "category": "juice"},
        ],
    },
    {
        "name": "Mixers",
        "category": "mixer",
        "children": [
            {"name": "Soda Water", "category": "mixer"},
            {"name": "Tonic Water", "category": "mixer"},
            {"name": "Ginger Beer", "category": "mixer"},
            {"name": "Ginger Ale", "category": "mixer"},
            {"name": "Cola", "category": "mixer"},
            {"name": "Lemon-Lime Soda", "category": "mixer"},
            {"name": "Club Soda", "category": "mixer"},
            {"name": "Coconut Cream", "category": "mixer"},
            {"name": "Coconut Milk", "category": "mixer"},
            {"name": "Cream", "category": "mixer"},
            {"name": "Half and Half", "category": "mixer"},
            {"name": "Milk", "category": "mixer"},
            {"name": "Egg White", "category": "mixer"},
            {"name": "Whole Egg", "category": "mixer"},
            {"name": "Coffee", "category": "mixer"},
            {"name": "Espresso", "category": "mixer"},
            {"name": "Water", "category": "mixer"},
            {"name": "Cold Water", "category": "mixer"},
            {"name": "Hot Water", "category": "mixer"},
            {"name": "Tea", "category": "mixer"},
        ],
    },
    {
        "name": "Garnishes",
        "category": "garnish",
        "children": [
            {"name": "Lemon Wheel", "category": "garnish"},
            {"name": "Lemon Twist", "category": "garnish"},
            {"name": "Lime Wheel", "category": "garnish"},
            {"name": "Lime Wedge", "category": "garnish"},
            {"name": "Orange Slice", "category": "garnish"},
            {"name": "Orange Peel", "category": "garnish"},
            {"name": "Cherry", "category": "garnish"},
            {"name": "Maraschino Cherry", "category": "garnish"},
            {"name": "Olive", "category": "garnish"},
            {"name": "Cocktail Onion", "category": "garnish"},
            {"name": "Mint Sprig", "category": "garnish"},
            {"name": "Basil Leaf", "category": "garnish"},
            {"name": "Cucumber Slice", "category": "garnish"},
            {"name": "Celery Stalk", "category": "garnish"},
            {"name": "Pineapple Wedge", "category": "garnish"},
            {"name": "Nutmeg", "category": "garnish"},
            {"name": "Cinnamon Stick", "category": "garnish"},
            {"name": "Star Anise", "category": "garnish"},
            {"name": "Salt Rim", "category": "garnish"},
            {"name": "Sugar Rim", "category": "garnish"},
        ],
    },
    {
        "name": "Condiments",
        "category": "other",
        "children": [
            {"name": "Tabasco", "category": "other"},
            {"name": "Worcestershire Sauce", "category": "other"},
            {"name": "Horseradish", "category": "other"},
            {"name": "Sugar", "category": "other"},
            {"name": "Brown Sugar", "category": "other"},
            {"name": "Honey", "category": "other"},
            {"name": "Salt", "category": "other"},
            {"name": "Pepper", "category": "other"},
        ],
    },
]

# Substitution pairs: (ingredient_name, substitute_name, notes)
SEED_SUBSTITUTIONS: list[tuple[str, str, str]] = [
    ("Campari", "Aperol", "Sweeter and lower ABV — lighter bitterness"),
    ("Aperol", "Campari", "More bitter and higher ABV"),
    ("Cointreau", "Triple Sec", "Less refined but works in most recipes"),
    ("Triple Sec", "Cointreau", "Higher quality, cleaner orange flavor"),
    ("Grand Marnier", "Cointreau", "Less cognac depth but similar orange profile"),
    ("Bourbon", "Rye Whiskey", "Spicier, less sweet — works in most bourbon cocktails"),
    ("Rye Whiskey", "Bourbon", "Sweeter, rounder — works in most rye cocktails"),
    ("Light Rum", "Gold Rum", "Slightly richer flavor, similar function"),
    ("Dark Rum", "Aged Rum", "Different depth profile but similar role"),
    ("Dry Vermouth", "Lillet Blanc", "Fruitier and sweeter — adjust proportions"),
    ("London Dry Gin", "Plymouth Gin", "Softer juniper, slightly sweeter"),
    ("Blanco Tequila", "Mezcal", "Adds smokiness — use less if substituting"),
    ("Simple Syrup", "Rich Simple Syrup", "Use about 74% of the volume (2:1)"),
    ("Rich Simple Syrup", "Simple Syrup", "Use about 136% of the volume (1:1)"),
    ("Honey Syrup", "Agave Syrup", "Similar sweetness, different flavor profile"),
    ("Agave Syrup", "Honey Syrup", "Similar sweetness, different flavor profile"),
    ("Lemon Juice", "Lime Juice", "Different citrus profile but similar acidity"),
    ("Lime Juice", "Lemon Juice", "Different citrus profile but similar acidity"),
    ("Soda Water", "Club Soda", "Virtually identical — use interchangeably"),
    ("Club Soda", "Soda Water", "Virtually identical — use interchangeably"),
    ("Champagne", "Prosecco", "Less complex but similar effervescence"),
    ("Prosecco", "Champagne", "More complex, drier finish"),
]


def _insert_tree(
    session_add,
    nodes: list[dict],
    parent_id: int | None,
    created: list[Ingredient],
) -> None:
    """Recursively build Ingredient objects from the seed tree."""
    for node in nodes:
        ing = Ingredient(
            name=node["name"],
            category=node["category"],
            parent_id=parent_id,
            strength=node.get("strength"),
            description=node.get("description"),
        )
        session_add(ing)
        created.append(ing)
        children = node.get("children", [])
        if children:
            # Flush to get the ID before inserting children
            _insert_tree(session_add, children, ing, created)


async def seed_ingredients(session: AsyncSession) -> int:
    """Seed ingredient hierarchy if the table is empty. Returns count inserted."""
    result = await session.execute(select(Ingredient).limit(1))
    if result.scalars().first() is not None:
        logger.info("Ingredients already seeded, skipping")
        return 0

    logger.info("Seeding ingredient hierarchy...")
    created: list[Ingredient] = []

    # Insert root nodes and their children
    for root_node in SEED_INGREDIENTS:
        root = Ingredient(
            name=root_node["name"],
            category=root_node["category"],
            parent_id=None,
            strength=root_node.get("strength"),
        )
        session.add(root)
        await session.flush()  # Get root.id
        created.append(root)

        for child_node in root_node.get("children", []):
            await _insert_children(session, child_node, root.id, created)

    await session.commit()
    count = len(created)
    logger.info(f"Seeded {count} ingredients")

    # Now seed substitutions
    await _seed_substitutions(session)

    return count


async def _insert_children(
    session: AsyncSession,
    node: dict,
    parent_id: int,
    created: list[Ingredient],
) -> None:
    """Recursively insert ingredient children."""
    ing = Ingredient(
        name=node["name"],
        category=node["category"],
        parent_id=parent_id,
        strength=node.get("strength"),
        description=node.get("description"),
    )
    session.add(ing)
    await session.flush()  # Get ing.id for children
    created.append(ing)

    for child_node in node.get("children", []):
        await _insert_children(session, child_node, ing.id, created)


async def _seed_substitutions(session: AsyncSession) -> None:
    """Seed ingredient substitution pairs."""
    result = await session.execute(select(IngredientSubstitution).limit(1))
    if result.scalars().first() is not None:
        return

    # Build name → id lookup
    result = await session.execute(select(Ingredient))
    name_to_id: dict[str, int] = {}
    for ing in result.scalars().all():
        name_to_id[ing.name] = ing.id

    count = 0
    for ing_name, sub_name, notes in SEED_SUBSTITUTIONS:
        ing_id = name_to_id.get(ing_name)
        sub_id = name_to_id.get(sub_name)
        if ing_id and sub_id:
            session.add(IngredientSubstitution(
                ingredient_id=ing_id,
                substitute_id=sub_id,
                notes=notes,
            ))
            count += 1

    await session.commit()
    logger.info(f"Seeded {count} substitutions")
