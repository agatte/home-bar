"""API tests for recipe endpoints."""


class TestRecipesCRUD:

    async def _create_ingredient(self, client, name="Bourbon"):
        resp = await client.post("/api/ingredients/", json={
            "name": name, "category": "spirit",
        })
        return resp.json()["id"]

    async def test_list_empty(self, client):
        resp = await client.get("/api/recipes/")
        assert resp.status_code == 200
        assert resp.json()["total"] == 0

    async def test_create(self, client):
        ing_id = await self._create_ingredient(client)
        resp = await client.post("/api/recipes/", json={
            "name": "Old Fashioned",
            "instructions": "Stir with ice.",
            "ingredients": [{
                "ingredient_id": ing_id,
                "amount": 2.0,
                "unit": "oz",
            }],
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Old Fashioned"
        assert data["slug"] == "old-fashioned"

        for search in ("BOURbon", "fashioned"):
            result = await client.get("/api/recipes/", params={"search": search})
            assert [r["id"] for r in result.json()["recipes"]] == [data["id"]]
        for search in ("tequila", "%"):
            result = await client.get("/api/recipes/", params={"search": search})
            assert result.json()["total"] == 0

    async def test_create_duplicate_name_409(self, client):
        await client.post("/api/recipes/", json={
            "name": "Margarita",
            "instructions": "Shake.",
        })
        resp = await client.post("/api/recipes/", json={
            "name": "Margarita",
            "instructions": "Stir.",
        })
        assert resp.status_code == 409

    async def test_get_by_id(self, client):
        create = await client.post("/api/recipes/", json={
            "name": "Test Recipe",
            "instructions": "Test.",
        })
        recipe_id = create.json()["id"]
        resp = await client.get(f"/api/recipes/{recipe_id}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Test Recipe"

    async def test_get_by_slug(self, client):
        await client.post("/api/recipes/", json={
            "name": "Whiskey Sour",
            "instructions": "Shake.",
        })
        resp = await client.get("/api/recipes/whiskey-sour")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Whiskey Sour"

    async def test_get_not_found(self, client):
        resp = await client.get("/api/recipes/9999")
        assert resp.status_code == 404

    async def test_update(self, client):
        create = await client.post("/api/recipes/", json={
            "name": "Draft",
            "instructions": "Draft instructions.",
        })
        recipe_id = create.json()["id"]
        resp = await client.put(f"/api/recipes/{recipe_id}", json={
            "instructions": "Final instructions.",
        })
        assert resp.status_code == 200
        assert resp.json()["instructions"] == "Final instructions."

    async def test_delete(self, client):
        create = await client.post("/api/recipes/", json={
            "name": "Delete Me",
            "instructions": "Gone.",
        })
        recipe_id = create.json()["id"]
        resp = await client.delete(f"/api/recipes/{recipe_id}")
        assert resp.status_code == 200

        resp = await client.get(f"/api/recipes/{recipe_id}")
        assert resp.status_code == 404

    async def test_toggle_favorite(self, client):
        create = await client.post("/api/recipes/", json={
            "name": "Fav Test",
            "instructions": "Test.",
        })
        recipe_id = create.json()["id"]
        resp = await client.post(f"/api/recipes/{recipe_id}/favorite")
        assert resp.status_code == 200
        assert resp.json()["is_favorite"] is True

        # Toggle back
        resp = await client.post(f"/api/recipes/{recipe_id}/favorite")
        assert resp.json()["is_favorite"] is False

    async def test_scale(self, client):
        ing_id = await self._create_ingredient(client)
        create = await client.post("/api/recipes/", json={
            "name": "Scale Test",
            "instructions": "Test.",
            "ingredients": [{
                "ingredient_id": ing_id,
                "amount": 2.0,
                "unit": "oz",
            }],
        })
        recipe_id = create.json()["id"]
        resp = await client.get(f"/api/recipes/{recipe_id}/scale?servings=2")
        assert resp.status_code == 200
        ings = resp.json()["ingredients"]
        assert ings[0]["amount"] == 4.0

    async def test_list_with_search(self, client):
        await client.post("/api/recipes/", json={
            "name": "Margarita",
            "instructions": "Shake.",
        })
        await client.post("/api/recipes/", json={
            "name": "Manhattan",
            "instructions": "Stir.",
        })
        resp = await client.get("/api/recipes/?search=marg")
        assert resp.status_code == 200
        assert resp.json()["total"] == 1
