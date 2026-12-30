"""Quick Start and HomeHub must use the same inventory-based menu."""


async def test_stock_menu_both_guest_views(client, stocked_drink, ingredient_tree, sample_recipes):
    mocktail = (await client.post("/api/recipes/", json={
        "name": "Lemon cup", "category": "mocktail", "instructions": "Shake.",
        "ingredients": [{"ingredient_id": ingredient_tree["lemon_juice"].id, "amount": 15, "unit": "ml"}],
    })).json()["id"]
    expected = {stocked_drink, mocktail}
    options = (await client.get("/api/party/options")).json()["recipes"]
    assert {r["id"] for r in options if r["ready"]} == expected
    for body in (None, {"name": "Friday"}):
        start = await client.post("/api/party/activate", json=body)
        assert set(start.json()["session"]["menu_recipe_ids"]) == expected
        for path in ("menu", "guest-menu"):
            guest = (await client.get("/api/party/" + path)).json()
            assert {r["id"] for r in guest["recipes"]} == expected
        assert (await client.post("/api/orders", json={
            "guest_name": "Guest", "recipe_id": sample_recipes["daiquiri"].id,
        })).status_code == 409
        await client.post("/api/party/deactivate")


async def test_empty_selection_never_opens_catalogue(client, sample_recipes):
    for body in (None, {"menu_recipe_ids": []}, {"menu_recipe_ids": [99999]}):
        assert (await client.post("/api/party/activate", json=body)).status_code == 409
        assert not (await client.get("/api/party")).json()["active"]
