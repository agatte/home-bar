"""API tests for suggestion endpoints."""


class TestSuggestionsAPI:

    async def test_stocked_standalone_ingredient(self, client):
        ingredient = await client.post("/api/ingredients/", json={
            "name": "House Gin", "category": "spirit",
        })
        ingredient_id = ingredient.json()["id"]
        await client.post("/api/bottles/", json={
            "name": "House Gin", "ingredient_id": ingredient_id,
        })
        await client.post("/api/recipes/", json={
            "name": "House Pour", "instructions": "Pour over ice.",
            "ingredients": [{"ingredient_id": ingredient_id, "amount": 1, "unit": "oz"}],
        })
        result = (await client.get("/api/suggestions")).json()["suggestions"][0]
        assert result["matched_count"] == 1
        assert result["ingredient_names"] == ["House Gin"]
        other = await client.post("/api/ingredients/", json={
            "name": "Seasonal shrub", "category": "mixer",
        })
        await client.post("/api/recipes/", json={
            "name": "Shrub", "instructions": "Stir.",
            "ingredients": [{"ingredient_id": other.json()["id"], "amount": 1, "unit": "oz"}],
        })
        recipes = await client.get("/api/recipes/?makeable=true&strict=true")
        assert [r["name"] for r in recipes.json()["recipes"]] == ["House Pour"]

    async def test_get_suggestions_empty(self, client):
        resp = await client.get("/api/suggestions")
        assert resp.status_code == 200
        data = resp.json()
        assert data["suggestions"] == []
        assert data["count"] == 0

    async def test_get_suggestions_with_data(
        self, client, ingredient_tree, sample_bottles, sample_recipes
    ):
        resp = await client.get("/api/suggestions?max_missing=2")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] > 0
        for suggestion in data["suggestions"]:
            assert suggestion["ingredient_names"]
            assert suggestion["ignored_required_count"] >= 0

    async def test_random_no_makeable(self, client):
        resp = await client.get("/api/suggestions/random")
        assert resp.status_code == 404

    async def test_shopping_list_empty(self, client):
        resp = await client.get("/api/suggestions/shopping-list")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 0

    async def test_cocktail_of_the_day_empty(self, client):
        resp = await client.get("/api/suggestions/cocktail-of-the-day")
        assert resp.status_code == 404

    async def test_cocktail_of_the_day_returns_recipe(
        self, client, ingredient_tree, sample_bottles, sample_recipes
    ):
        resp = await client.get("/api/suggestions/cocktail-of-the-day")
        assert resp.status_code == 200
        data = resp.json()
        assert "name" in data
        assert "slug" in data

    async def test_cocktail_of_the_day_stable_within_day(
        self, client, ingredient_tree, sample_bottles, sample_recipes
    ):
        first = (await client.get("/api/suggestions/cocktail-of-the-day")).json()
        second = (await client.get("/api/suggestions/cocktail-of-the-day")).json()
        assert first["id"] == second["id"]
