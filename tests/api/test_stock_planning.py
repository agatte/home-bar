"""Host inventory, matching and delivery use the same measured pours."""
import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from backend.database import _run_migrations


async def test_existing_stock_survives_migration():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.exec_driver_sql("CREATE TABLE bottles (current_amount_pct INTEGER)")
        await conn.exec_driver_sql("INSERT INTO bottles VALUES (67)")
        await _run_migrations(conn)
        await _run_migrations(conn)
        row = await conn.exec_driver_sql("SELECT current_amount_pct, remaining_ml FROM bottles")
        assert row.one() == (67, None)
    await engine.dispose()


async def add_stock(client, name, ingredient, pct, size=500):
    response = await client.post("/api/bottles/", json={
        "name": name, "ingredient_id": ingredient, "volume_ml": size,
        "current_amount_pct": pct,
    })
    assert response.status_code == 201
    return response.json()["id"]


async def deliver(client, recipe):
    order = await client.post("/api/orders", json={"recipe_id": recipe, "guest_name": "Test"})
    path = "/api/orders/" + str(order.json()["id"])
    for status in ("making", "ready"):
        assert (await client.patch(path + "/status", json={"status": status})).is_success
    assert (await client.post(path + "/complete?deduct_stock=true")).is_success
    assert (await client.post(path + "/complete?deduct_stock=true")).status_code == 400


async def test_batch_pours_and_duplicate_delivery(client, ingredient_tree):
    whiskey = ingredient_tree["whiskey"].id
    bourbon = ingredient_tree["bourbon"].id
    child = await add_stock(client, "First bourbon", bourbon, 10)
    exact = await add_stock(client, "House whiskey", whiskey, 5)
    spare = await add_stock(client, "Backup bourbon", bourbon, 8)
    response = await client.post("/api/recipes/", json={
        "name": "Split pour", "instructions": "Stir.",
        "ingredients": [
            {"ingredient_id": whiskey, "amount": 4, "unit": "cl"},
            {"ingredient_id": bourbon, "amount": 30, "unit": "ml"},
            {"ingredient_id": bourbon, "amount": 50, "unit": "ml", "is_optional": True},
            {"ingredient_id": whiskey, "amount": 50, "unit": "ml", "is_garnish": True},
        ],
    })
    rid = response.json()["id"]
    url = f"/api/recipes/{rid}/availability"
    single = (await client.get(url)).json()
    assert single["truly_missing_count"] == 0
    assert len({i["line_id"] for i in single["ingredients"]}) == 4
    assert sum(i["status"] == "optional" for i in single["ingredients"]) == 2
    batch = (await client.get(url, params={"servings": 2})).json()
    assert sum(i.get("short_ml", 0) for i in batch["ingredients"]) == pytest.approx(25)
    assert batch["truly_missing_count"] == 1
    await client.post("/api/party/activate")
    await deliver(client, rid)
    stocks = (await client.get("/api/bottles/")).json()["bottles"]
    assert {b["id"]: b["current_amount_pct"] for b in stocks} == {exact: 0, child: 1, spare: 8}
    assert (await client.get(url)).json()["truly_missing_count"] > 0
    assert (await client.get("/api/recipes/?makeable=true&strict=true")).json()["total"] == 0
    assert (await client.get("/api/suggestions")).json()["count"] == 0


async def test_small_pours_and_manual_refill(client, ingredient_tree):
    ing = ingredient_tree["bourbon"].id
    bid = await add_stock(client, "Test stock", ing, 100, 1000)
    recipe = await client.post("/api/recipes/", json={
        "name": "Small pours", "instructions": "Stir.",
        "ingredients": [
            {"ingredient_id": ing, "amount": 2, "unit": "ml"},
            {"ingredient_id": ing, "amount": 1, "unit": "splash"},
        ],
    })
    await client.post("/api/party/activate")
    for _ in range(2):
        await deliver(client, recipe.json()["id"])
    path = f"/api/bottles/{bid}"
    assert (await client.put(path, json={"notes": "Opened"})).json()["remaining_ml"] == 996
    assert (await client.patch(path + "/stock", json={"amount_pct": 100})).json()["remaining_ml"] is None
    assert (await client.put(path, json={"volume_ml": 0})).status_code == 422


async def test_similar_names_are_not_stock(client, ingredient_tree):
    parent = ingredient_tree["whiskey"].id
    await add_stock(client, "Bourbon", ingredient_tree["bourbon"].id, 100)
    sibling = await client.post("/api/ingredients/", json={
        "name": "Bourbon Cream", "category": "liqueur", "parent_id": parent,
    })
    recipe = await client.post("/api/recipes/", json={
        "name": "Cream drink", "instructions": "Mix.",
        "ingredients": [{"ingredient_id": sibling.json()["id"], "amount": 1, "unit": "oz"}],
    })
    url = f"/api/recipes/{recipe.json()['id']}/availability"
    line = (await client.get(url)).json()["ingredients"][0]
    assert line["status"] not in ("have", "substitute")
    assert not line["in_stock"]
