"""API tests for party mode endpoints."""
from unittest.mock import AsyncMock, patch


class TestPartyAPI:

    async def test_get_party_inactive(self, client):
        resp = await client.get("/api/party")
        assert resp.status_code == 200
        assert resp.json()["active"] is False

    @patch("backend.services.home_hub_service.trigger_mode", new_callable=AsyncMock)
    @patch("backend.services.home_hub_service.play_playlist", new_callable=AsyncMock)
    async def test_activate(self, mock_play, mock_mode, client, stocked_drink):
        resp = await client.post("/api/party/activate", json={
            "name": "Test Party",
        })
        assert resp.status_code in (200, 201)
        assert resp.json()["active"] is True
        mock_mode.assert_not_called()
        mock_play.assert_not_called()

    async def test_deactivate(self, client):
        resp = await client.post("/api/party/deactivate")
        assert resp.status_code == 200

    async def test_history(self, client):
        resp = await client.get("/api/party/history")
        assert resp.status_code == 200
        data = resp.json()
        assert "sessions" in data

    async def test_menu(self, client):
        resp = await client.get("/api/party/menu")
        assert resp.status_code == 200
