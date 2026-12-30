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
    option = (await client.get("/api/party/options")).json()["recipes"][0]
    assert option["availability"] == "review" and "Check quantity" in option["reasons"][0]
    assert (await client.post("/api/party/activate")).status_code == 409
    await client.post("/api/party/activate", json={"menu_recipe_ids": [recipe.json()["id"]]})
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


async def ingredient(client, name):
    response = await client.post("/api/ingredients/", json={"name": name})
    return response.json()["id"]


async def drink(client, ids):
    response = await client.post("/api/recipes/", json={
        "name": "Test cup", "instructions": "Top with cold water.",
        "ingredients": [{"ingredient_id": i, "amount": 1, "unit": "oz"} for i in ids],
    })
    return response.json()["id"]


async def preview(client, rid):
    return (await client.post("/api/party/plan/preview", json={
        "name": "Test", "guests": 2, "rounds": 1, "drinks": [{"id": rid}],
    })).json()


async def test_staples_and_pantry(client):
    water, hot, ice, sugar, lemon, fresh = [await ingredient(client, name) for name in
        ("Water", "Hot Water", "Ice", "Sugar", "Lemon Juice", "Fresh Lemon Juice")]
    await add_stock(client, "Legacy", hot, 1)
    await add_stock(client, "Juice", fresh, 100)
    assert (await client.get("/api/bottles/?low_stock=true")).json()["count"] == 0
    assert (await client.get("/api/status")).json()["bar_summary"]["low_stock_count"] == 0
    rid = await drink(client, [water, hot, ice, sugar, lemon])
    path = "/api/preferences/staples"
    assert (await client.put(path, json=["Tonic Water"])).status_code == 422
    assert (await client.post("/api/party/activate")).status_code == 409
    assert (await client.put(path, json=["Sugar"])).is_success
    assert (await client.get(path)).json()["items"] == [{"name": "Sugar", "enabled": True}]
    lines = (await client.get(f"/api/recipes/{rid}/availability")).json()["ingredients"]
    assert all(i["status"] == "have" for i in lines)
    assert {i["ingredient_name"] for i in lines if i["staple"]} == {"Water", "Cold Water", "Ice", "Sugar"}
    report = await preview(client, rid)
    assert not report["manual"] and [i["id"] for i in report["ingredients"]] == [lemon]
    assert (await client.post("/api/party/activate")).is_success
    await deliver(client, rid)
    bottles = (await client.get("/api/bottles/")).json()["bottles"]
    assert next(b for b in bottles if b["name"] == "Legacy")["remaining_ml"] is None
    assert (await client.put(path, json=[])).is_success
    assert (await client.get("/api/party/options")).json()["recipes"][0]["reasons"] == ["Sugar not stocked"]


async def test_specialty_mixers_and_brand_aliases(client):
    brand = await ingredient(client, "Bulleit Bourbon")
    await add_stock(client, "House", brand, 100)
    names = ["Bourbon Whiskey", "Soda Water", "Tonic Water", "Coconut Water", "Ice Cream"]
    rid = await drink(client, [await ingredient(client, n) for n in names])
    lines = (await client.get(f"/api/recipes/{rid}/availability")).json()["ingredients"]
    assert [i["ingredient_name"] for i in lines if i["in_stock"]] == [names[0]]
    assert not any(i["staple"] for i in lines)


@pytest.mark.parametrize("reverse", [False, True])
async def test_syrup_swap_across_service(client, reverse):
    simple = await ingredient(client, "Simple Syrup")
    rich = await ingredient(client, "Rich Simple Syrup")
    target, source = (rich, simple) if reverse else (simple, rich)
    expected = 29.5735295625 * (1.3562 if reverse else 1 / 1.3562)
    await add_stock(client, "Syrup", source, 100, 100)
    rid = await drink(client, [target])
    option = (await client.get("/api/party/options")).json()["recipes"][0]
    assert not option["ready"] and option["availability"] == "swap"
    assert (await client.get("/api/status")).json()["bar_summary"]["makeable_count"] == 0
    url = f"/api/recipes/{rid}/availability"
    line = (await client.get(url + "?servings=2")).json()["ingredients"][0]
    assert line["adjusted"] and line["required_ml"] == pytest.approx(expected * 2)
    assert not (await client.get(url + "?servings=6")).json()["ingredients"][0]["adjusted"]
    item = (await preview(client, rid))["ingredients"][0]
    assert item["id"] == source and item["need"] == pytest.approx(expected * 2)
    await client.post("/api/party/activate", json={"menu_recipe_ids": [rid]})
    await deliver(client, rid)
    remaining = (await client.get("/api/bottles/")).json()["bottles"][0]["remaining_ml"]
    assert remaining == pytest.approx(100 - expected)


async def test_lemonade_prefers_full_original_then_full_swap(client):
    juice, fresh, simple, rich, hot = [await ingredient(client, name) for name in
        ("Lemon Juice", "Fresh Lemon Juice", "Simple Syrup", "Rich Simple Syrup", "Hot Water")]
    await add_stock(client, "Juice", fresh, 100)
    await add_stock(client, "Regular", simple, 8)
    await add_stock(client, "Rich", rich, 100)
    rid = await drink(client, [juice, simple, hot])
    assert (await client.get("/api/party/options")).json()["recipes"][0]["ready"]
    assert (await client.get("/api/recipes/?makeable=true&strict=true")).json()["total"] == 1
    assert (await client.get("/api/status")).json()["bar_summary"]["makeable_count"] == 1
    report = await preview(client, rid)
    assert {i["id"] for i in report["ingredients"]} == {juice, rich}
    await client.post("/api/party/activate")
    await deliver(client, rid)
    option = (await client.get("/api/party/options")).json()["recipes"][0]
    assert option["availability"] == "swap"
    await deliver(client, rid)
    stock = (await client.get("/api/bottles/")).json()["bottles"]
    balances = {b["name"]: b["remaining_ml"] for b in stock}
    assert balances["Regular"] == pytest.approx(40 - 29.5735295625)
    assert balances["Rich"] == pytest.approx(500 - 29.5735295625 / 1.3562)
