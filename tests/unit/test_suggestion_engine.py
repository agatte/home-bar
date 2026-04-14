"""Tests for suggestion engine — inventory matching, suggestions, shopping list."""
import pytest

from backend.models import Bottle, Recipe, RecipeIngredient
from backend.services import suggestion_engine


class TestBuildInventoryIngredientSet:

    async def test_empty_inventory(self, db_session, ingredient_tree):
        result = await suggestion_engine.build_inventory_ingredient_set(db_session)
        assert result == set()

    async def test_single_bottle_includes_ancestors(
        self, db_session, ingredient_tree, sample_bottles
    ):
        result = await suggestion_engine.build_inventory_ingredient_set(db_session)
        tree = ingredient_tree
        # Maker's Mark (bourbon) -> {Bourbon, Whiskey} but NOT Spirits (root)
        assert tree["bourbon"].id in result
        assert tree["whiskey"].id in result
        assert tree["spirits"].id not in result

    async def test_root_categories_excluded(
        self, db_session, ingredient_tree, sample_bottles
    ):
        result = await suggestion_engine.build_inventory_ingredient_set(db_session)
        tree = ingredient_tree
        assert tree["spirits"].id not in result
        assert tree["mixers"].id not in result
        assert tree["liqueurs"].id not in result

    async def test_inactive_bottle_excluded(
        self, db_session, ingredient_tree, sample_bottles
    ):
        sample_bottles["makers"].is_active = False
        await db_session.commit()
        result = await suggestion_engine.build_inventory_ingredient_set(db_session)
        assert ingredient_tree["bourbon"].id not in result

    async def test_empty_bottle_excluded(
        self, db_session, ingredient_tree, sample_bottles
    ):
        sample_bottles["makers"].current_amount_pct = 0
        await db_session.commit()
        result = await suggestion_engine.build_inventory_ingredient_set(db_session)
        assert ingredient_tree["bourbon"].id not in result

    async def test_name_variant_matching(
        self, db_session, ingredient_tree, sample_bottles
    ):
        """Bottle for 'Lemon Juice' should also match 'Fresh Lemon Juice'."""
        result = await suggestion_engine.build_inventory_ingredient_set(db_session)
        tree = ingredient_tree
        assert tree["lemon_juice"].id in result
        assert tree["fresh_lemon"].id in result  # variant matched

    async def test_short_names_no_false_match(self, db_session, ingredient_tree):
        """Names shorter than 4 chars should not false-match."""
        from backend.models import Ingredient, Bottle

        gin = Ingredient(name="Gin", category="spirit", parent_id=ingredient_tree["spirits"].id)
        db_session.add(gin)
        await db_session.flush()
        db_session.add(Bottle(
            name="Tanqueray", ingredient_id=gin.id,
            current_amount_pct=100, is_active=True,
        ))
        await db_session.commit()

        result = await suggestion_engine.build_inventory_ingredient_set(db_session)
        assert gin.id in result
        # "Gin" is 3 chars -- should not match "Angostura Bitters" or other long names
        assert ingredient_tree["angostura"].id not in result


class TestGetSuggestions:

    async def test_fully_makeable_returned(
        self, db_session, ingredient_tree, sample_bottles, sample_recipes
    ):
        # Add angostura and simple syrup bottles so Old Fashioned is fully makeable
        db_session.add_all([
            Bottle(
                name="Angostura", ingredient_id=ingredient_tree["angostura"].id,
                current_amount_pct=100, is_active=True,
            ),
            Bottle(
                name="Simple Syrup", ingredient_id=ingredient_tree["simple_syrup"].id,
                current_amount_pct=100, is_active=True,
            ),
        ])
        await db_session.commit()

        results = await suggestion_engine.get_suggestions(db_session, max_missing=0)
        names = [s["recipe"]["name"] for s in results]
        assert "Old Fashioned" in names

    async def test_missing_excluded_at_zero_tolerance(
        self, db_session, ingredient_tree, sample_bottles, sample_recipes
    ):
        results = await suggestion_engine.get_suggestions(db_session, max_missing=0)
        names = [s["recipe"]["name"] for s in results]
        assert "Whiskey Sour" not in names

    async def test_missing_included_with_tolerance(
        self, db_session, ingredient_tree, sample_bottles, sample_recipes
    ):
        results = await suggestion_engine.get_suggestions(db_session, max_missing=1)
        names = [s["recipe"]["name"] for s in results]
        assert "Whiskey Sour" in names

    async def test_optional_ingredients_ignored(
        self, db_session, ingredient_tree, sample_bottles
    ):
        recipe = Recipe(
            name="Optional Test", slug="optional-test",
            category="classic", instructions="Test.",
        )
        db_session.add(recipe)
        await db_session.flush()
        db_session.add_all([
            RecipeIngredient(
                recipe_id=recipe.id,
                ingredient_id=ingredient_tree["bourbon"].id,
                amount=2.0, unit="oz",
            ),
            RecipeIngredient(
                recipe_id=recipe.id,
                ingredient_id=ingredient_tree["angostura"].id,
                amount=1.0, unit="dash",
                is_optional=True,
            ),
        ])
        await db_session.commit()

        results = await suggestion_engine.get_suggestions(db_session, max_missing=0)
        names = [s["recipe"]["name"] for s in results]
        assert "Optional Test" in names

    async def test_garnish_ignored(
        self, db_session, ingredient_tree, sample_bottles
    ):
        recipe = Recipe(
            name="Garnish Test", slug="garnish-test",
            category="classic", instructions="Test.",
        )
        db_session.add(recipe)
        await db_session.flush()
        db_session.add_all([
            RecipeIngredient(
                recipe_id=recipe.id,
                ingredient_id=ingredient_tree["bourbon"].id,
                amount=2.0, unit="oz",
            ),
            RecipeIngredient(
                recipe_id=recipe.id,
                ingredient_id=ingredient_tree["lime_juice"].id,
                amount=1.0, unit="oz",
                is_garnish=True,
            ),
        ])
        await db_session.commit()

        results = await suggestion_engine.get_suggestions(db_session, max_missing=0)
        names = [s["recipe"]["name"] for s in results]
        assert "Garnish Test" in names

    async def test_substitution_counts_as_matched(
        self, db_session, ingredient_tree, sample_bottles, sample_substitutions
    ):
        """Rye <-> Bourbon substitution: recipe needing Rye should match with Bourbon bottle."""
        recipe = Recipe(
            name="Rye Drink", slug="rye-drink",
            category="classic", instructions="Stir.",
        )
        db_session.add(recipe)
        await db_session.flush()
        db_session.add(RecipeIngredient(
            recipe_id=recipe.id,
            ingredient_id=ingredient_tree["rye"].id,
            amount=2.0, unit="oz",
        ))
        await db_session.commit()

        results = await suggestion_engine.get_suggestions(db_session, max_missing=0)
        names = [s["recipe"]["name"] for s in results]
        assert "Rye Drink" in names

    async def test_ancestor_match(
        self, db_session, ingredient_tree, sample_bottles
    ):
        """Recipe requiring 'Whiskey' should match when we have Bourbon."""
        recipe = Recipe(
            name="Whiskey Generic", slug="whiskey-generic",
            category="classic", instructions="Stir.",
        )
        db_session.add(recipe)
        await db_session.flush()
        db_session.add(RecipeIngredient(
            recipe_id=recipe.id,
            ingredient_id=ingredient_tree["whiskey"].id,
            amount=2.0, unit="oz",
        ))
        await db_session.commit()

        results = await suggestion_engine.get_suggestions(db_session, max_missing=0)
        names = [s["recipe"]["name"] for s in results]
        assert "Whiskey Generic" in names

    async def test_sorting_order(
        self, db_session, ingredient_tree, sample_bottles, sample_recipes
    ):
        db_session.add_all([
            Bottle(
                name="Angostura", ingredient_id=ingredient_tree["angostura"].id,
                current_amount_pct=100, is_active=True,
            ),
            Bottle(
                name="Simple Syrup", ingredient_id=ingredient_tree["simple_syrup"].id,
                current_amount_pct=100, is_active=True,
            ),
        ])
        await db_session.commit()

        results = await suggestion_engine.get_suggestions(db_session, max_missing=2)
        if len(results) >= 2:
            assert results[0]["truly_missing_count"] <= results[1]["truly_missing_count"]

    async def test_empty_db(self, db_session):
        results = await suggestion_engine.get_suggestions(db_session, max_missing=0)
        assert results == []


class TestGetShoppingList:

    async def test_ranks_by_unlock_count(
        self, db_session, ingredient_tree, sample_bottles, sample_recipes
    ):
        items = await suggestion_engine.get_shopping_list(db_session)
        if items:
            for i in range(len(items) - 1):
                assert items[i]["unlocks_count"] >= items[i + 1]["unlocks_count"]

    async def test_empty_when_no_recipes(self, db_session, ingredient_tree):
        items = await suggestion_engine.get_shopping_list(db_session)
        assert items == []


class TestGetRecipeAvailability:

    async def test_all_have(
        self, db_session, ingredient_tree, sample_bottles, sample_recipes
    ):
        db_session.add_all([
            Bottle(
                name="Angostura", ingredient_id=ingredient_tree["angostura"].id,
                current_amount_pct=100, is_active=True,
            ),
            Bottle(
                name="Simple Syrup", ingredient_id=ingredient_tree["simple_syrup"].id,
                current_amount_pct=100, is_active=True,
            ),
        ])
        await db_session.commit()

        result = await suggestion_engine.get_recipe_availability(
            db_session, sample_recipes["old_fashioned"].id
        )
        assert result is not None
        assert result["truly_missing_count"] == 0
        for ing in result["ingredients"]:
            assert ing["status"] in ("have", "optional")

    async def test_missing_ingredient(
        self, db_session, ingredient_tree, sample_bottles, sample_recipes
    ):
        result = await suggestion_engine.get_recipe_availability(
            db_session, sample_recipes["whiskey_sour"].id
        )
        assert result is not None
        assert result["truly_missing_count"] == 1
        missing = [i for i in result["ingredients"] if i["status"] == "missing"]
        assert len(missing) == 1
        assert missing[0]["ingredient_name"] == "Simple Syrup"

    async def test_nonexistent_recipe(self, db_session, ingredient_tree):
        result = await suggestion_engine.get_recipe_availability(db_session, 9999)
        assert result is None


class TestGetSimilarRecipes:

    async def test_shared_ingredients_ranked(
        self, db_session, ingredient_tree, sample_recipes
    ):
        results = await suggestion_engine.get_similar_recipes(
            db_session, sample_recipes["old_fashioned"].id
        )
        if results:
            assert results[0]["name"] == "Whiskey Sour"

    async def test_limit_respected(
        self, db_session, ingredient_tree, sample_recipes
    ):
        results = await suggestion_engine.get_similar_recipes(
            db_session, sample_recipes["old_fashioned"].id, limit=1
        )
        assert len(results) <= 1

    async def test_nonexistent_recipe(self, db_session):
        results = await suggestion_engine.get_similar_recipes(db_session, 9999)
        assert results == []
