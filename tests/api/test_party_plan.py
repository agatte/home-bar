"""Planning stays separate from live service and guest access."""


async def test_shared_plan(client, ingredient_tree):
    base = "/api/party/plan"
    whiskey = ingredient_tree["whiskey"].id
    bourbon = ingredient_tree["bourbon"].id
    await client.post("/api/bottles/", json={
        "name": "House", "ingredient_id": bourbon, "volume_ml": 500, "current_amount_pct": 20,
    })
    drinks = []
    for i, iid in enumerate([whiskey, bourbon, bourbon]):
        response = await client.post("/api/recipes/", json={
            "name": f"Drink {i}", "instructions": "Stir.",
            "ingredients": [
                {"ingredient_id": iid, "amount": 2, "unit": "cl"},
                {"ingredient_id": whiskey, "amount": 1, "unit": "dash"},
                {"ingredient_id": whiskey, "amount": 5, "unit": "ml", "is_optional": True},
            ],
        })
        drinks.append({"id": response.json()["id"]})
    plan = {"name": "Garden", "guests": 4, "rounds": 2, "drinks": drinks}
    assert (await client.get(base)).json()["plan"] is None
    report = (await client.post(base + "/preview", json=plan)).json()
    assert report["total"] == 8 and sorted(report["servings"].values()) == [2, 3, 3]
    assert sum(i["need"] for i in report["ingredients"]) == 160
    assert sum(i["short"] for i in report["ingredients"]) == 60
    assert len(report["ingredients"]) == 2
    assert {i["kind"]: i["amount"] for i in report["manual"]} == {"Check": 8, "Optional": 40}
    drinks[0]["servings"] = 6
    report = (await client.post(base + "/preview", json=plan)).json()
    assert sorted(report["servings"].values()) == [1, 1, 6]
    saved = (await client.put(base, json=plan)).json()
    assert saved["version"] == 1 and (await client.get(base)).json()["plan"] == saved
    assert (await client.put(base, json=plan)).status_code == 409
    assert (await client.post(base + "/start?version=0")).status_code == 409
    assert not (await client.get("/api/party/guest-menu")).json()["active"]
    assert (await client.get("/api/bottles/")).json()["bottles"][0]["current_amount_pct"] == 20
    started = (await client.post(base + "/start?version=1")).json()["session"]
    assert (await client.post(base + "/start?version=1")).status_code == 409
    # HomeHub Social repeats activation without a body.
    assert (await client.post("/api/party/activate")).json()["session"] == started
    assert started["menu_recipe_ids"] == [d["id"] for d in drinks]
    assert "guests" not in (await client.get("/api/party/guest-menu")).json()


async def test_invalid_plans(client):
    path = "/api/party/plan"
    plan = {"guests": 3, "rounds": 1, "drinks": [{"id": 42}]}
    for invalid in [{"guests": 0}, {"rounds": -1}, {"drinks": []}, {"drinks": plan["drinks"] * 2}]:
        assert (await client.put(path, json=plan | invalid)).status_code == 422
    assert (await client.put(path, json=plan)).status_code == 409
    assert (await client.get(path)).json()["plan"] is None


async def test_shopping_by_package_and_recipe(client, ingredient_tree):
    whiskey = ingredient_tree["whiskey"].id
    path = "/api/party/plan"
    drinks = []
    for name in ["Highball", "Sour"]:
        recipe = (await client.post("/api/recipes/", json={
            "name": name, "instructions": "Stir.",
            "ingredients": [{"ingredient_id": whiskey, "amount": 45, "unit": "ml"},
                            {"ingredient_id": whiskey, "amount": 1, "unit": "dash"}],
        })).json()
        drinks.append({"id": recipe["id"], "servings": 10})
    plan = {"estimate": False, "guests": 30, "drinks": drinks}
    basic = (await client.post(path + "/preview", json=plan)).json()
    assert basic["total"] == 2
    item, = basic["ingredients"]
    assert item["short"] == 90 and item["package"] == {"size": 750, "count": 1}
    assert item["drinks"] == basic["manual"][0]["drinks"] == ["Highball", "Sour"]
    assert (await client.put(path, json=plan)).json()["estimate"] is False
    plan["estimate"] = True
    report = (await client.post(path + "/preview", json=plan)).json()
    assert report["total"] == 20
    assert report["ingredients"][0]["package"]["count"] == 2
    await client.post("/api/bottles/", json={
        "name": "House", "ingredient_id": whiskey, "volume_ml": 500, "current_amount_pct": 80,
    })
    item, = (await client.post(path + "/preview", json=plan)).json()["ingredients"]
    assert item["short"] == 500 and item["package"] == {"size": 500, "count": 1}


async def test_planned_service_without_homehub(client, stocked_drink):
    path = "/api/party/plan"
    plan = {"estimate": False, "guests": 2, "drinks": [{"id": stocked_drink}]}
    saved = (await client.put(path, json=plan)).json()
    assert not (await client.get("/api/party")).json()["active"]
    live = (await client.post(path + "/start", params={"version": saved["version"]})).json()
    assert live["session"]["menu_recipe_ids"] == [stocked_drink]
    ticket = (await client.post("/api/orders", json={
        "recipe_id": stocked_drink, "guest_name": "Lee", "session_id": live["session"]["id"],
    })).json()
    order = f"/api/orders/{ticket['id']}"
    for state in ("making", "ready"):
        assert (await client.patch(order + "/status", json={"status": state})).json()["status"] == state
    assert (await client.post(order + "/complete?deduct_stock=true")).json()["status"] == "delivered"
    assert (await client.post("/api/party/deactivate")).is_success
    assert not (await client.get("/api/party")).json()["active"]
    assert (await client.get(path)).json()["plan"] == saved
