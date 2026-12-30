"""Tests for suggestion engine — inventory matching, suggestions, shopping list."""

from backend.models import Bottle, Ingredient, Recipe, RecipeIngredient
from backend.services import preferences_service, suggestion_engine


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
        from backend.models import Bottle, Ingredient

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


class TestRarityAwareMatching:
    """Ingredients used by ≤ rare_threshold recipes are auto-treated as optional."""

    async def test_rare_ingredient_skipped_when_missing(
        self, db_session, ingredient_tree, sample_bottles
    ):
        """A recipe needing only 1 obscure thing + things you have should be makeable."""
        # Add a rare ingredient (used only by this one recipe)
        asafoetida = Ingredient(
            name="Asafoetida",
            category="other",
            parent_id=ingredient_tree["mixers"].id,
        )
        db_session.add(asafoetida)
        await db_session.flush()

        recipe = Recipe(
            name="Strange Drink", slug="strange-drink",
            category="classic", instructions="Mix.",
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
                ingredient_id=asafoetida.id,
                amount=1.0, unit="dash",
            ),
        ])
        await db_session.commit()

        results = await suggestion_engine.get_suggestions(db_session, max_missing=0)
        names = [s["recipe"]["name"] for s in results]
        assert "Strange Drink" in names

    async def test_rare_ingredient_status_in_availability(
        self, db_session, ingredient_tree, sample_bottles
    ):
        """Recipe detail shows 'rare' status for obscure missing ingredients."""
        asafoetida = Ingredient(
            name="Asafoetida",
            category="other",
            parent_id=ingredient_tree["mixers"].id,
        )
        db_session.add(asafoetida)
        await db_session.flush()
        recipe = Recipe(
            name="Strange Drink", slug="strange-drink",
            category="classic", instructions="Mix.",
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
                ingredient_id=asafoetida.id,
                amount=1.0, unit="dash",
            ),
        ])
        await db_session.commit()

        result = await suggestion_engine.get_recipe_availability(db_session, recipe.id)
        assert result is not None
        statuses = {i["ingredient_name"]: i["status"] for i in result["ingredients"]}
        assert statuses["Asafoetida"] == "rare"
        assert result["truly_missing_count"] == 0

    async def test_rare_threshold_zero_disables_skip(
        self, db_session, ingredient_tree, sample_bottles
    ):
        """rare_threshold=0 reverts to old behavior (no auto-skip)."""
        # Use Daiquiri from sample_recipes — needs Light Rum (1 use), Lime Juice (1 use), Simple Syrup
        # User has Bourbon + Lemon Juice — none of these match.
        # With rare_threshold=2, all three are rare → makeable. With rare_threshold=0, all are missing.
        from backend.models import Recipe as R
        from backend.models import RecipeIngredient as RI
        recipe = R(name="Threshold Test", slug="threshold-test",
                   category="classic", instructions="Mix.")
        db_session.add(recipe)
        await db_session.flush()
        db_session.add(RI(
            recipe_id=recipe.id,
            ingredient_id=ingredient_tree["light_rum"].id,
            amount=2.0, unit="oz",
        ))
        await db_session.commit()

        # With aggressive threshold — Light Rum is rare → recipe is makeable
        results_rare = await suggestion_engine.get_suggestions(
            db_session, max_missing=0, rare_threshold=2
        )
        # With threshold=0, only ingredients used by 0 recipes are skipped — Light Rum has 1 use
        results_strict = await suggestion_engine.get_suggestions(
            db_session, max_missing=0, rare_threshold=0
        )
        rare_names = [s["recipe"]["name"] for s in results_rare]
        strict_names = [s["recipe"]["name"] for s in results_strict]
        assert "Threshold Test" in rare_names
        assert "Threshold Test" not in strict_names


class TestParentClassSubstitution:
    """Parent ingredient in inventory satisfies child recipe ingredient as substitute."""

    async def test_parent_in_inventory_matches_child(
        self, db_session, ingredient_tree
    ):
        """Have generic Whiskey bottle, recipe needs Bourbon — should be substitute match."""
        # Add a Whiskey bottle (the parent of Bourbon)
        db_session.add(Bottle(
            name="Generic Whiskey",
            ingredient_id=ingredient_tree["whiskey"].id,
            current_amount_pct=100, is_active=True,
        ))
        await db_session.flush()

        recipe = Recipe(
            name="Bourbon Drink", slug="bourbon-drink",
            category="classic", instructions="Stir.",
        )
        db_session.add(recipe)
        await db_session.flush()
        db_session.add(RecipeIngredient(
            recipe_id=recipe.id,
            ingredient_id=ingredient_tree["bourbon"].id,
            amount=2.0, unit="oz",
        ))
        await db_session.commit()

        result = await suggestion_engine.get_recipe_availability(db_session, recipe.id)
        assert result is not None
        bourbon_status = next(i for i in result["ingredients"] if i["ingredient_name"] == "Bourbon")
        assert bourbon_status["status"] == "substitute"
        assert bourbon_status["substitute_name"] == "Whiskey"
        assert result["truly_missing_count"] == 0


class TestIgnoredIngredients:
    """User-ignored ingredients are treated as effectively-optional."""

    async def test_ignored_ingredient_skips_match(
        self, db_session, ingredient_tree, sample_bottles, sample_recipes
    ):
        """Adding an ingredient to ignore list makes recipes needing it makeable."""
        # Simple Syrup is used by 3 recipes from sample_recipes (not rare).
        # User has bourbon + lemons via sample_bottles.
        recipe = Recipe(
            name="Sour Test", slug="sour-test",
            category="classic", instructions="Shake.",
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
                ingredient_id=ingredient_tree["simple_syrup"].id,
                amount=0.75, unit="oz",
            ),
        ])
        await db_session.commit()

        # Without ignore: missing simple syrup
        before = await suggestion_engine.get_recipe_availability(db_session, recipe.id)
        assert before["truly_missing_count"] == 1

        # Add Simple Syrup to ignore list
        await preferences_service.add_ignored(
            db_session, ingredient_tree["simple_syrup"].id
        )

        # After ignore: status='ignored', truly_missing=0
        after = await suggestion_engine.get_recipe_availability(db_session, recipe.id)
        statuses = {i["ingredient_name"]: i["status"] for i in after["ingredients"]}
        assert statuses["Simple Syrup"] == "ignored"
        assert after["truly_missing_count"] == 0


class TestDownRankJunkRecipes:
    """Recipes with more rare-required ingredients sort lower."""

    async def test_clean_recipe_ranks_above_rare_recipe(
        self, db_session, ingredient_tree, sample_bottles
    ):
        """Two recipes with 0 truly-missing should sort by rare_required_count ASC."""
        # Add a rare ingredient under Mixers
        weird = Ingredient(
            name="Weird Thing", category="other",
            parent_id=ingredient_tree["mixers"].id,
        )
        another = Ingredient(
            name="Another Weird", category="other",
            parent_id=ingredient_tree["mixers"].id,
        )
        db_session.add_all([weird, another])
        await db_session.flush()

        clean = Recipe(name="Clean Drink", slug="clean", category="classic", instructions="Stir.")
        junky = Recipe(name="Junk Drink", slug="junky", category="classic", instructions="Stir.")
        db_session.add_all([clean, junky])
        await db_session.flush()
        db_session.add_all([
            # Clean: just bourbon (have), nothing rare
            RecipeIngredient(
                recipe_id=clean.id,
                ingredient_id=ingredient_tree["bourbon"].id,
                amount=2.0, unit="oz",
            ),
            # Junk: bourbon (have) + 2 rare ingredients
            RecipeIngredient(
                recipe_id=junky.id,
                ingredient_id=ingredient_tree["bourbon"].id,
                amount=2.0, unit="oz",
            ),
            RecipeIngredient(
                recipe_id=junky.id,
                ingredient_id=weird.id, amount=1.0, unit="dash",
            ),
            RecipeIngredient(
                recipe_id=junky.id,
                ingredient_id=another.id, amount=1.0, unit="dash",
            ),
        ])
        await db_session.commit()

        results = await suggestion_engine.get_suggestions(db_session, max_missing=0)
        names = [s["recipe"]["name"] for s in results]
        # Both should appear (rare ingredients auto-skipped → both makeable)
        assert "Clean Drink" in names
        assert "Junk Drink" in names
        # Clean (0 rare) should come before Junk (2 rare)
        assert names.index("Clean Drink") < names.index("Junk Drink")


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
