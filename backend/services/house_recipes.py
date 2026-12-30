"""One-time catalogue additions and repairs for known import patterns."""
from sqlalchemy import select

from backend.models import AppSetting, Ingredient, Recipe, RecipeIngredient
from backend.services.import_pipeline import (
    import_recipes,
    imported_garnish,
    normalize_measurement,
)

VERSION = "catalogue:house-1"


class HouseRecipes:
    async def get_all_drinks(self):
        def drink(name, glass, steps, ingredients, alcohol=True):
            return {
                "name": name, "id": name.lower().replace(" ", "-"), "glass_type": glass,
                "instructions": steps, "is_alcoholic": alcohol,
                "ingredients": [{"name": n, "measure": m} for n, m in ingredients],
            }

        honey = [("Honey", "12 ml"), ("Hot Water", "12 ml")]
        dissolve = "Stir the honey into the hot water until smooth. Let it cool. "
        return [
            drink("Gold Rush", "rocks", dissolve +
                  "Shake the honey syrup, bourbon and lemon juice with ice. Strain over fresh ice.",
                  [("Bourbon", "60 ml"), ("Lemon Juice", "22 ml"), *honey]),
            drink("Bourbon Sour", "rocks",
                  "Shake bourbon, lemon juice and simple syrup with ice. Strain over ice.",
                  [("Bourbon", "60 ml"), ("Lemon Juice", "25 ml"), ("Simple Syrup", "20 ml")]),
            drink("Whiskey Smash", "rocks",
                  "Gently press the mint into the syrup. Add bourbon, lemon juice and ice. Shake and double strain over ice.",
                  [("Bourbon", "60 ml"), ("Lemon Juice", "20 ml"), ("Simple Syrup", "15 ml"), ("Mint", "6 leaves")]),
            drink("Bourbon and Cola", "highball",
                  "Fill a glass with ice. Pour in bourbon, top with cola and stir gently.",
                  [("Bourbon", "45 ml"), ("Cola", "120 ml")]),
            drink("Honey Lemonade", "highball", dissolve +
                  "Stir in lemon juice and cold water. Serve over ice.",
                  [("Lemon Juice", "35 ml"), ("Cold Water", "120 ml"), *honey], False),
            drink("Espresso Martini", "coupe",
                  "Cool the espresso. Shake all ingredients hard with ice. Double strain into a chilled glass.",
                  [("Vodka", "45 ml"), ("Coffee Liqueur", "20 ml"), ("Espresso", "30 ml"), ("Simple Syrup", "10 ml")]),
        ]


async def update_catalogue(session):
    if await session.get(AppSetting, VERSION):
        return
    rows = await session.execute(
        select(RecipeIngredient, Ingredient, Recipe.instructions)
        .join(Ingredient, Ingredient.id == RecipeIngredient.ingredient_id)
        .join(Recipe, Recipe.id == RecipeIngredient.recipe_id)
        .where(Recipe.source.in_(("cocktaildb", "mocktails_curated")),
               RecipeIngredient.original_text.is_not(None), RecipeIngredient.is_optional.is_(False))
    )
    for line, ing, instructions in rows:
        text = line.original_text
        if "juice of" in text.casefold() and line.unit == "whole":
            line.amount, _ = normalize_measurement(text)
        if line.is_garnish and not imported_garnish(ing, line.unit, text, instructions):
            line.is_garnish = False
    stats = await import_recipes(HouseRecipes(), session, source_name="house")
    if stats["errors"]:
        raise RuntimeError("House recipe import incomplete")
    session.add(AppSetting(key=VERSION, value={"complete": True}))
    await session.commit()
