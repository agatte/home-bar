"""API tests for health and status endpoints."""


class TestHealth:

    async def test_health_check(self, client):
        resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["service"] == "Home Bar"

    async def test_status_endpoint(self, client):
        resp = await client.get("/api/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "bar_summary" in data
        assert "total_bottles" in data["bar_summary"]
        assert "total_recipes" in data["bar_summary"]
