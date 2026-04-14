"""API tests for bottle endpoints."""
import pytest


class TestBottlesCRUD:

    async def _create_ingredient(self, client, name="Bourbon"):
        resp = await client.post("/api/ingredients/", json={
            "name": name, "category": "spirit",
        })
        return resp.json()["id"]

    async def test_list_empty(self, client):
        resp = await client.get("/api/bottles/")
        assert resp.status_code == 200
        assert resp.json()["count"] == 0

    async def test_create(self, client):
        ing_id = await self._create_ingredient(client)
        resp = await client.post("/api/bottles/", json={
            "name": "Maker's Mark",
            "ingredient_id": ing_id,
            "volume_ml": 750,
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Maker's Mark"
        assert data["current_amount_pct"] == 100

    async def test_create_invalid_ingredient_404(self, client):
        resp = await client.post("/api/bottles/", json={
            "name": "Ghost Bottle",
            "ingredient_id": 9999,
        })
        assert resp.status_code == 404

    async def test_get_by_id(self, client):
        ing_id = await self._create_ingredient(client)
        create = await client.post("/api/bottles/", json={
            "name": "Test", "ingredient_id": ing_id,
        })
        bottle_id = create.json()["id"]
        resp = await client.get(f"/api/bottles/{bottle_id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Test"

    async def test_get_not_found(self, client):
        resp = await client.get("/api/bottles/9999")
        assert resp.status_code == 404

    async def test_update(self, client):
        ing_id = await self._create_ingredient(client)
        create = await client.post("/api/bottles/", json={
            "name": "Old Name", "ingredient_id": ing_id,
        })
        bottle_id = create.json()["id"]
        resp = await client.put(f"/api/bottles/{bottle_id}", json={
            "name": "New Name",
        })
        assert resp.status_code == 200
        assert resp.json()["name"] == "New Name"

    async def test_delete_soft(self, client):
        ing_id = await self._create_ingredient(client)
        create = await client.post("/api/bottles/", json={
            "name": "Delete Me", "ingredient_id": ing_id,
        })
        bottle_id = create.json()["id"]
        resp = await client.delete(f"/api/bottles/{bottle_id}")
        assert resp.status_code == 200

        # Should be hidden from default list (is_active=True filter)
        resp = await client.get("/api/bottles/")
        names = [b["name"] for b in resp.json()["bottles"]]
        assert "Delete Me" not in names

    async def test_adjust_stock_absolute(self, client):
        ing_id = await self._create_ingredient(client)
        create = await client.post("/api/bottles/", json={
            "name": "Test", "ingredient_id": ing_id,
        })
        bottle_id = create.json()["id"]
        resp = await client.patch(f"/api/bottles/{bottle_id}/stock", json={
            "amount_pct": 50,
        })
        assert resp.status_code == 200
        assert resp.json()["current_amount_pct"] == 50

    async def test_adjust_stock_delta(self, client):
        ing_id = await self._create_ingredient(client)
        create = await client.post("/api/bottles/", json={
            "name": "Test", "ingredient_id": ing_id,
        })
        bottle_id = create.json()["id"]
        resp = await client.patch(f"/api/bottles/{bottle_id}/stock", json={
            "delta_pct": -20,
        })
        assert resp.status_code == 200
        assert resp.json()["current_amount_pct"] == 80

    async def test_low_stock(self, client):
        ing_id = await self._create_ingredient(client)
        create = await client.post("/api/bottles/", json={
            "name": "Almost Empty", "ingredient_id": ing_id,
        })
        bottle_id = create.json()["id"]
        await client.patch(f"/api/bottles/{bottle_id}/stock", json={
            "amount_pct": 5,
        })
        resp = await client.get("/api/bottles/low-stock")
        assert resp.status_code == 200
        names = [b["name"] for b in resp.json()["bottles"]]
        assert "Almost Empty" in names
