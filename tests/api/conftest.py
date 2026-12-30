"""API test fixtures — httpx AsyncClient with test DB override."""
import pytest
from httpx import ASGITransport, AsyncClient

from backend.database import get_session
from backend.main import app


@pytest.fixture
async def client(db_session):
    """AsyncClient that uses the test db_session instead of the real database."""

    async def override_get_session():
        yield db_session

    app.dependency_overrides[get_session] = override_get_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def stocked_drink(client, sample_bottles, ingredient_tree):
    response = await client.post("/api/recipes/", json={
        "name": "Test pour", "instructions": "Pour.",
        "ingredients": [{"ingredient_id": ingredient_tree["bourbon"].id, "amount": 30, "unit": "ml"}],
    })
    return response.json()["id"]
