"""API tests for suggestion endpoints."""
import pytest


class TestSuggestionsAPI:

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
