"""Host browsing across the index, detail and stock-ranked discovery."""
from backend.services.flavors import profile


def test_flavor_words():
    assert "Strong" not in profile(["Ginger Beer"])
    assert "Strong" in profile(["Dry Gin"])
    assert {"Citrus", "Sweet", "Sour"} <= set(profile(["Lime", "Simple Syrup"]))


async def test_flavor_filters_and_recommendations(client):
    async def ingredient(name, stocked=True):
        response = await client.post("/api/ingredients/", json={"name": name})
        item = response.json()["id"]
        if stocked:
            await client.post("/api/bottles/", json={"name": name, "ingredient_id": item})
        return item

    mint = await ingredient("House Mint")
    lime = await ingredient("House Lime")
    syrup = await ingredient("House Syrup")
    coffee = await ingredient("House Espresso", False)

    async def drink(name, items):
        lines = [{"ingredient_id": item, "amount": 1, "unit": "oz"} for item in items]
        lines.append({"ingredient_id": coffee, "is_garnish": True})
        result = await client.post("/api/recipes/", json={
            "name": name, "category": "mocktail", "instructions": "Stir.", "ingredients": lines,
        })
        assert result.status_code == 201
        return result.json()

    favorite = await drink("Mojito", [mint, lime])
    similar = await drink("Garden", [mint, syrup])
    await drink("Amber", [syrup])
    unavailable = await drink("Affogato", [coffee])

    for recipe in (favorite, unavailable):
        path = f"/api/recipes/{recipe['id']}"
        for _ in range(2):
            assert (await client.put(path, json={"is_favorite": True})).json()["is_favorite"]

    query = {"search": "herbal house", "flavor": "Refreshing", "category": "mocktail", "limit": 1}
    first = (await client.get("/api/recipes/", params=query)).json()
    assert first["total"] == 2
    assert first["recipes"][0]["id"] == similar["id"]
    assert "Coffee" not in first["recipes"][0]["flavors"]
    filtered = (await client.get("/api/recipes/", params={**query, "is_favorite": True})).json()
    assert filtered["total"] == 1
    assert filtered["recipes"][0]["flavors"] == favorite["flavors"]

    suggestions = (await client.get("/api/suggestions?max_missing=2")).json()["suggestions"]
    assert [s["recipe"]["name"] for s in suggestions] == ["Mojito", "Garden", "Amber", "Affogato"]
    assert "Herbal" in suggestions[1]["shared_flavors"]
    assert suggestions[1]["recipe"]["flavors"] == similar["flavors"]


async def test_shopping_picks_are_independent_and_idempotent(client, ingredient_tree):
    path = "/api/preferences/shopping"
    first, second = [ingredient_tree[k].id for k in ("bourbon", "lemon_juice")]
    for item in (first, second, first):
        assert (await client.put(f"{path}/{item}?saved=true")).is_success
    assert {i["id"] for i in (await client.get(path)).json()["items"]} == {first, second}
    for _ in range(2):
        assert (await client.put(f"{path}/{first}?saved=false")).is_success
    assert [i["id"] for i in (await client.get(path)).json()["items"]] == [second]
    assert (await client.put(f"{path}/999999?saved=true")).status_code == 404
