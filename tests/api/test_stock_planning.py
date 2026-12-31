"""Host inventory, matching and delivery use the same measured pours."""
import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from backend.database import _run_migrations
from backend.services.house_recipes import update_catalogue
from backend.services.import_pipeline import normalize_measurement
from backend.services.seed_data import seed_ingredients


async def test_existing_stock_survives_migration():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.exec_driver_sql("CREATE TABLE bottles (current_amount_pct INTEGER)")
        await conn.exec_driver_sql("INSERT INTO bottles VALUES (67)")
        await _run_migrations(conn)
        await _run_migrations(conn)
        row = await conn.exec_driver_sql("SELECT current_amount_pct, remaining_ml, stock_unit, quantity FROM bottles")
        assert row.one() == (67, None, "ml", None)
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


async def test_solid_stock_and_always_available(client):
    sugar = await ingredient(client, "Sugar")
    banana = await ingredient(client, "Banana")
    tree = (await client.get("/api/ingredients/tree")).json()["tree"]
    assert {i["name"]: i["suggested_unit"] for i in tree} == {"Banana": "count", "Sugar": "on_hand"}
    base = "/api/bottles/"
    tub = (await client.post(base, json={
        "ingredient_id": sugar, "name": "Tub", "stock_unit": "on_hand",
    })).json()
    fruit = {"ingredient_id": banana, "name": "Fruit", "stock_unit": "count"}
    assert (await client.get("/api/preferences/staples")).json()["items"] == [{"name": "Sugar", "enabled": False}]
    assert (await client.post(base, json=fruit)).status_code == 422
    bid = (await client.post(base, json=fruit | {"quantity": 3})).json()["id"]
    assert (await client.patch(f"{base}{bid}/stock", json={"amount_pct": 35})).status_code == 422
    rid = (await client.post("/api/recipes/", json={
        "name": "Fruit cooler", "instructions": "Blend.",
        "ingredients": [{"ingredient_id": banana, "amount": 2, "unit": "whole"},
                        {"ingredient_id": sugar, "amount": 1, "unit": "tsp"}],
    })).json()["id"]
    report = await preview(client, rid)
    item, = report["ingredients"]
    assert item == {"name": "Banana", "id": banana, "unit": "count", "need": 4, "short": 1,
                    "package": {"size": 1, "count": 1}, "drinks": item["drinks"]}
    assert len(item["drinks"]) == 1
    assert (await client.post("/api/party/activate")).is_success
    await deliver(client, rid)
    assert (await client.get(base + str(bid))).json()["quantity"] == 1
    assert (await client.get(base + str(tub["id"]))).json()["quantity"] is None
    assert (await client.put(base + str(tub["id"]), json={"stock_unit": "g", "quantity": 10})).is_success
    await client.put(base + str(bid), json={"quantity": 2})
    await deliver(client, rid)
    assert (await client.get(base + str(tub["id"]))).json()["quantity"] == 6
    assert (await client.get(base + str(bid))).json()["quantity"] == 0


async def test_import_cleanup_and_house_drinks(client, db_session):
    await seed_ingredients(db_session)
    mint = await ingredient(client, "Mint")
    fruit = await ingredient(client, "Lemon")
    lines = [{"ingredient_id": mint, "amount": 8, "unit": "leaf", "original_text": "8 leaves Mint", "is_garnish": True},
             {"ingredient_id": fruit, "amount": 1, "unit": "whole", "original_text": "Juice of 1/2 Lemon"},
             {"ingredient_id": mint, "amount": 1, "unit": "sprig", "original_text": "1 sprig Mint", "is_garnish": True}]
    for source in ["cocktaildb", "custom"]:
        response = await client.post("/api/recipes/", json={
            "name": source, "source": source, "instructions": "Muddle mint. Garnish with a sprig.", "ingredients": lines,
        })
        assert response.is_success
    await update_catalogue(db_session)
    await update_catalogue(db_session)
    imported = (await client.get("/api/recipes/cocktaildb")).json()["ingredients"]
    assert not imported[0]["is_garnish"] and imported[2]["is_garnish"]
    assert imported[1]["amount"] == normalize_measurement("Juice of ½ Lemon")[0] == 0.5
    assert (await client.get("/api/recipes/custom")).json()["ingredients"][0]["is_garnish"]
    gold = (await client.get("/api/recipes/gold-rush")).json()
    for line in gold["ingredients"]:
        if line["ingredient_name"] != "Hot Water":
            await add_stock(client, line["ingredient_name"], line["ingredient_id"], 100)
    menu = (await client.get("/api/party/options")).json()["recipes"]
    assert len(menu) == 8
    assert next(r for r in menu if r["name"] == "Gold Rush")["ready"]
    assert not next(r for r in menu if r["name"] == "Whiskey Smash")["ready"]


async def test_adjusted_swaps_and_manual_coffee(client):
    whiskey, bourbon, lemon, juice, sugar, syrup, coffee, espresso = [
        await ingredient(client, name) for name in ("Blended whiskey", "Bourbon", "Lemon", "Fresh Lemon Juice",
                                                  "Sugar", "Simple Syrup", "Coffee", "Espresso")]
    for i in (bourbon, juice, syrup, espresso):
        await add_stock(client, str(i), i, 100)
    rid = (await client.post("/api/recipes/", json={
        "name": "Test sour", "instructions": "Shake.", "ingredients": [
            {"ingredient_id": whiskey, "amount": 60, "unit": "ml"},
            {"ingredient_id": lemon, "amount": 0.5, "unit": "whole", "original_text": "Juice of 1/2 Lemon"},
            {"ingredient_id": sugar, "amount": 1, "unit": "tsp"},
        ],
    })).json()["id"]
    await drink(client, [coffee])
    options = (await client.get("/api/party/options")).json()["recipes"]
    assert {r["name"]: r["availability"] for r in options} == {"Test sour": "swap", "Test cup": "review"}
    assert {i["id"]: i["need"] for i in (await preview(client, rid))["ingredients"]} == {
        bourbon: 120, juice: 30, syrup: 12.8}
    await client.post("/api/party/activate", json={"menu_recipe_ids": [rid]})
    await deliver(client, rid)
    bottles = (await client.get("/api/bottles/")).json()["bottles"]
    assert {b["ingredient_id"]: b["remaining_ml"] for b in bottles} == {
        bourbon: 440, juice: 485, syrup: 493.6, espresso: None}


async def test_one_away_matches_shopping(client):
    juice, milk, tea = [await ingredient(client, n) for n in ("Apple Juice", "Milk", "Tea")]
    for n, ids in enumerate([[juice], [juice, juice], [milk], [milk, tea]]):
        await client.post("/api/recipes/", json={"name": f"Drink {n}", "instructions": "Mix.",
            "ingredients": [{"ingredient_id": iid, "amount": 1, "unit": "oz"} for iid in ids]})
    rows = (await client.get("/api/party/options")).json()["recipes"]
    assert [r["one_away"] for r in rows] == [juice, juice, milk, None]
    items = (await client.get("/api/suggestions/shopping-list")).json()["items"]
    assert [(i["ingredient_id"], i["unlocks_count"]) for i in items] == [(juice, 2), (milk, 1)]
