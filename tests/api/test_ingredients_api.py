"""API tests for ingredient endpoints."""
import pytest


class TestIngredientsCRUD:

    async def test_list_empty(self, client):
        resp = await client.get("/api/ingredients/")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 0

    async def test_create(self, client):
        resp = await client.post("/api/ingredients/", json={
            "name": "Spirits",
            "category": "spirit",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Spirits"

    async def test_create_with_parent(self, client):
        # Create parent
        resp = await client.post("/api/ingredients/", json={
            "name": "Spirits",
            "category": "spirit",
        })
        parent_id = resp.json()["id"]

        # Create child
        resp = await client.post("/api/ingredients/", json={
            "name": "Whiskey",
            "category": "spirit",
            "parent_id": parent_id,
        })
        assert resp.status_code == 201
        assert resp.json()["parent_id"] == parent_id

    async def test_create_invalid_parent_404(self, client):
        resp = await client.post("/api/ingredients/", json={
            "name": "Orphan",
            "category": "spirit",
            "parent_id": 9999,
        })
        assert resp.status_code == 404

    async def test_get_by_id(self, client):
        create = await client.post("/api/ingredients/", json={
            "name": "Bourbon",
            "category": "spirit",
        })
        ing_id = create.json()["id"]
        resp = await client.get(f"/api/ingredients/{ing_id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Bourbon"

    async def test_get_not_found(self, client):
        resp = await client.get("/api/ingredients/9999")
        assert resp.status_code == 404

    async def test_update(self, client):
        create = await client.post("/api/ingredients/", json={
            "name": "Borbon",
            "category": "spirit",
        })
        ing_id = create.json()["id"]
        resp = await client.put(f"/api/ingredients/{ing_id}", json={
            "name": "Bourbon",
        })
        assert resp.status_code == 200
        assert resp.json()["name"] == "Bourbon"

    async def test_get_tree(self, client):
        await client.post("/api/ingredients/", json={
            "name": "Spirits",
            "category": "spirit",
        })
        resp = await client.get("/api/ingredients/tree")
        assert resp.status_code == 200
        data = resp.json()
        assert "tree" in data
        assert len(data["tree"]) >= 1

    async def test_list_with_search(self, client):
        await client.post("/api/ingredients/", json={
            "name": "Bourbon",
            "category": "spirit",
        })
        await client.post("/api/ingredients/", json={
            "name": "Vodka",
            "category": "spirit",
        })
        resp = await client.get("/api/ingredients/?search=bourbon")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 1
        assert data["ingredients"][0]["name"] == "Bourbon"
