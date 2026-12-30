"""API tests for order endpoints."""
from unittest.mock import AsyncMock, patch

import pytest


class TestOrdersCRUD:

    @pytest.fixture(autouse=True)
    async def open_party(self, active_party):
        # Legacy unrestricted parties must still validate newly added recipes.
        assert active_party.menu_recipe_ids is None

    async def _create_recipe(self, client):
        resp = await client.post("/api/recipes/", json={
            "name": "Test Cocktail",
            "instructions": "Stir.",
        })
        return resp.json()["id"]

    async def test_create_order(self, client):
        recipe_id = await self._create_recipe(client)
        resp = await client.post("/api/orders", json={
            "recipe_id": recipe_id,
            "guest_name": "Alice",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "pending"
        assert data["guest_name"] == "Alice"

    async def test_create_order_invalid_recipe(self, client):
        resp = await client.post("/api/orders", json={
            "recipe_id": 9999,
            "guest_name": "Alice",
        })
        assert resp.status_code == 400

    async def test_list_orders(self, client):
        recipe_id = await self._create_recipe(client)
        await client.post("/api/orders", json={
            "recipe_id": recipe_id,
            "guest_name": "Alice",
        })
        resp = await client.get("/api/orders")
        assert resp.status_code == 200
        assert resp.json()["count"] == 1

    async def test_get_queue(self, client):
        recipe_id = await self._create_recipe(client)
        await client.post("/api/orders", json={
            "recipe_id": recipe_id,
            "guest_name": "Alice",
        })
        resp = await client.get("/api/orders/queue")
        assert resp.status_code == 200
        assert resp.json()["count"] == 1

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_update_status(self, mock_lights, client):
        recipe_id = await self._create_recipe(client)
        create = await client.post("/api/orders", json={
            "recipe_id": recipe_id,
            "guest_name": "Alice",
        })
        order_id = create.json()["id"]
        resp = await client.patch(f"/api/orders/{order_id}/status", json={
            "status": "making",
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "making"

    async def test_update_status_invalid_transition(self, client):
        recipe_id = await self._create_recipe(client)
        create = await client.post("/api/orders", json={
            "recipe_id": recipe_id,
            "guest_name": "Alice",
        })
        order_id = create.json()["id"]
        resp = await client.patch(f"/api/orders/{order_id}/status", json={
            "status": "delivered",
        })
        assert resp.status_code == 400

    async def test_update_status_not_found(self, client):
        resp = await client.patch("/api/orders/9999/status", json={
            "status": "making",
        })
        assert resp.status_code == 404

    @patch("backend.services.order_service.home_hub_service.set_cocktail_lights", new_callable=AsyncMock)
    async def test_complete_order(self, mock_lights, client):
        recipe_id = await self._create_recipe(client)
        create = await client.post("/api/orders", json={
            "recipe_id": recipe_id,
            "guest_name": "Alice",
        })
        order_id = create.json()["id"]
        await client.patch(f"/api/orders/{order_id}/status", json={"status": "making"})
        await client.patch(f"/api/orders/{order_id}/status", json={"status": "ready"})
        resp = await client.post(f"/api/orders/{order_id}/complete")
        assert resp.status_code == 200
        assert resp.json()["status"] == "delivered"

    async def test_cancel_order(self, client):
        recipe_id = await self._create_recipe(client)
        create = await client.post("/api/orders", json={
            "recipe_id": recipe_id,
            "guest_name": "Alice",
        })
        order_id = create.json()["id"]
        resp = await client.delete(f"/api/orders/{order_id}")
        assert resp.status_code == 200
