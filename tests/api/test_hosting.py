"""Exercise HomeHub and guest workflow contracts without real devices."""
import asyncio
from unittest.mock import AsyncMock

import httpx
from pydantic import SecretStr

from backend.config import settings
from backend.services import home_hub_service as hub
from backend.services import party_service, suggestion_engine


async def test_home_hub_start_is_idempotent_without_echo(client, monkeypatch, stocked_drink):
    post = AsyncMock()
    monkeypatch.setattr(hub, "_post", post)
    first = (await client.post("/api/party/activate")).json()
    second = (await client.post("/api/party/activate")).json()
    assert first["active"] and first["session"]["id"] == second["session"]["id"]
    post.assert_not_called()


async def test_guest_menu_and_ready_queue(client, sample_recipes):
    recipe = sample_recipes["daiquiri"]
    item = {"guest_name": " Lee ", "recipe_id": recipe.id}
    assert (await client.post("/api/orders", json=item)).status_code == 409
    choices = (await client.get("/api/party/options")).json()["recipes"]
    assert [r["name"] for r in choices] == ["Daiquiri", "Old Fashioned", "Whiskey Sour"]
    start = await client.post("/api/party/activate", json={"menu_recipe_ids": [recipe.id]})
    party_id = start.json()["session"]["id"]
    for extra in ({"recipe_id": sample_recipes["old_fashioned"].id}, {"session_id": party_id + 1}):
        assert (await client.post("/api/orders", json=item | extra)).status_code == 409
    assert (await client.post("/api/orders", json=item | {"guest_name": " "})).status_code == 422
    order = (await client.post("/api/orders", json=item | {"session_id": party_id})).json()
    assert order["guest_name"] == "Lee"
    for state in ("making", "ready"):
        res = await client.patch(f"/api/orders/{order['id']}/status", json={"status": state})
        assert res.json()["status"] == state
    assert (await client.get("/api/orders/queue")).json()["count"] == 1
    end = await client.post("/api/party/deactivate")
    assert end.json()["stats"]["total_cancelled"] == 1
    await client.post("/api/party/activate", json={"menu_recipe_ids": [recipe.id]})
    assert (await client.get("/api/orders/queue")).json()["count"] == 0
    assert (await client.get("/api/orders")).json()["orders"][0]["status"] == "cancelled"


async def test_local_menu_has_one_party_snapshot(client, sample_recipes):
    path = "/api/party/menu"
    drink = sample_recipes["daiquiri"]
    await client.put("/api/party/venmo", json={"username": "demo"})
    assert (await client.get("/api/party")).json()["venmo_username"] == "demo"
    assert (await client.get(path)).json()["venmo_username"] is None
    start = await client.post("/api/party/activate", json={"name": "Garden", "menu_recipe_ids": [drink.id]})
    menu = (await client.get(path)).json()
    assert menu["session_id"] == start.json()["session"]["id"]
    assert menu["name"] == "Garden" and menu["venmo_username"] == "demo"
    assert "session" not in menu and "order_counts" not in menu
    assert [item["id"] for item in menu["recipes"]] == [drink.id]
    assert "venmo_username" not in (await client.get("/api/party/guest-menu")).json()
    await client.post("/api/party/deactivate")
    assert (await client.get(path)).json() == {
        "active": False, "session_id": None, "name": None, "last_call": False,
        "venmo_username": None, "recipes": [], "count": 0,
    }


async def test_stale_host_controls_cannot_close_a_new_party(client, stocked_drink):
    first = (await client.post("/api/party/activate")).json()["session"]["id"]
    assert (await client.post(f"/api/party/deactivate?session_id={first}")).is_success
    second = (await client.post("/api/party/activate")).json()["session"]["id"]
    for action in ("deactivate", "last-call"):
        assert (await client.post(f"/api/party/{action}?session_id={first}")).status_code == 409
    state = (await client.get("/api/party")).json()
    assert state["session"]["id"] == second and not state["last_call"]


async def test_invited_menu_and_ticket_projection(client, sample_recipes):
    path = "/api/party/guest-menu"
    closed = {"active": False, "session_id": None, "name": None, "last_call": False, "recipes": []}
    assert (await client.get(path)).json() == closed
    drink = sample_recipes["daiquiri"]
    await client.post("/api/party/activate", json={"name": "Friday", "menu_recipe_ids": [drink.id]})
    party = (await client.post("/api/party/activate")).json()["session"]
    assert (await client.get(path)).json() == {
        "active": True, "session_id": party["id"], "name": "Friday", "last_call": False,
        "recipes": [{"id": drink.id, "name": drink.name, "category": drink.category,
                     "glass_type": drink.glass_type}],
    }
    ticket = (await client.post("/api/orders", json={
        "recipe_id": drink.id, "session_id": party["id"], "guest_name": "Lee", "notes": "Less ice",
    })).json()
    order_id = ticket["id"]
    assert (await client.get(f"/api/orders/{order_id + 1}/progress")).status_code == 404
    for status in ("pending", "making", "ready", "delivered"):
        if status == "delivered":
            await client.post(f"/api/orders/{order_id}/complete")
        elif status != "pending":
            await client.patch(f"/api/orders/{order_id}/status", json={"status": status})
        assert (await client.get(f"/api/orders/{order_id}/progress")).json() == {
            "id": order_id, "session_id": party["id"], "recipe_name": drink.name, "status": status,
        }
    await client.post("/api/party/deactivate")
    assert (await client.get(path)).json() == closed


async def test_last_call_only_once_and_cancelled_on_end(client, monkeypatch, stocked_drink):
    waiting = asyncio.Event()

    async def fade(duration_minutes):
        assert duration_minutes == 15
        await waiting.wait()

    monkeypatch.setattr(hub, "run_last_call", fade)
    await client.post("/api/party/activate")
    await client.post("/api/party/last-call")
    task, = party_service.last_calls.values()
    await client.post("/api/party/last-call")
    assert list(party_service.last_calls.values()) == [task]
    await client.post("/api/party/deactivate")
    await asyncio.sleep(0)
    assert task.cancelled()
    new = (await client.post("/api/party/activate")).json()
    assert new["active"] and not new["last_call"]


async def test_unconfigured_fade_still_waits(monkeypatch):
    sleep = AsyncMock()
    monkeypatch.setattr(hub.asyncio, "sleep", sleep)
    await hub.run_last_call()
    sleep.assert_awaited_once_with(900)


async def test_homehub_cards_and_health(client, monkeypatch):
    assert (await client.get("http://bar.local:8001/health")).json()["local_ip"] == "bar.local"
    pick = {"name": "Sidecar", "slug": "sidecar"}
    suggest = AsyncMock(return_value=[{"recipe": pick}])
    monkeypatch.setattr(suggestion_engine, "get_suggestions", suggest)
    data = (await client.get("/api/status")).json()["bar_summary"]
    assert data["makeable_count"] == 1
    assert data["cocktail_suggestion"] == data["suggested"] == pick | {"image_url": None}
    suggest.assert_awaited_once()
    suggest.side_effect = RuntimeError("unavailable")
    assert (await client.get("/api/status")).json()["bar_summary"]["makeable_count"] is None


async def test_hub_rejection_does_not_change_volume(monkeypatch):
    monkeypatch.setattr(settings, "HOME_HUB_URL", "http://hub.test/")
    monkeypatch.setattr(settings, "HOME_HUB_API_KEY", SecretStr("test-only"))
    calls = []

    async def post(self, url, **kwargs):
        calls.append(url)
        assert kwargs["headers"] == {"X-API-Key": "test-only"}
        return httpx.Response(200, request=httpx.Request("POST", url), json={"status": "error"})

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    assert not await hub.play_playlist("Cocktail Hour")
    assert calls == ["http://hub.test/api/sonos/favorites/Cocktail Hour/play"]


async def test_stocked_items_visible_without_recipe(client, sample_bottles):
    response = await client.get("/api/ingredients/tree?only_in_recipes=true")

    def ids(nodes):
        for node in nodes:
            yield node["id"]
            yield from ids(node["children"])

    visible = set(ids(response.json()["tree"]))
    assert all(bottle.ingredient_id in visible for bottle in sample_bottles.values())


async def test_delivery_exactly_once(client, sample_recipes):
    await client.post("/api/party/activate", json={"menu_recipe_ids": [sample_recipes["daiquiri"].id]})
    order = (await client.post("/api/orders", json={
        "recipe_id": sample_recipes["daiquiri"].id, "guest_name": "Lee"
    })).json()
    assert order["created_at"].endswith("+00:00")
    path = f"/api/orders/{order['id']}"
    for stage in ("making", "ready"):
        await client.patch(path + "/status", json={"status": stage})
    assert (await client.post(path + "/complete?deduct_stock=true")).status_code == 200
    assert (await client.post(path + "/complete?deduct_stock=true")).status_code == 400
    assert (await client.get("/api/party/stats")).json()["total_orders"] == 1


async def test_dashboard_guests_and_closure(client, stocked_drink, monkeypatch):
    snapshot = AsyncMock(return_value={"mode": "social", "volume": 0})
    monkeypatch.setattr(hub, "room_snapshot", snapshot)
    assert (await client.get("/api/party/room")).json() == {}
    snapshot.assert_not_awaited()
    party = (await client.post("/api/party/activate")).json()["session"]
    room = (await client.get("/api/party/room")).json()
    assert room == {"mode": "social", "volume": 0, "session_id": party["id"]}
    for name in ("Lee", "LEE", "Sam"):
        ticket = (await client.post("/api/orders", json={"guest_name": name, "recipe_id": stocked_drink})).json()
    state = (await client.get("/api/party")).json()["session"]
    assert state["ordering_guests"] == 2 and state["order_counts"]["pending"] == 3
    await client.patch(f"/api/orders/{ticket['id']}/status", json={"status": "cancelled"})
    assert (await client.get("/api/party")).json()["session"]["ordering_guests"] == 1
    await client.post("/api/party/deactivate")
    assert (await client.get("/api/party/room")).json() == {}
    snapshot.assert_awaited_once()


async def test_last_call_never_raises_zero_or_overrides_a_manual_change(monkeypatch):
    monkeypatch.setattr(settings, "HOME_HUB_URL", "http://example.invalid")
    monkeypatch.setattr(settings, "HOME_HUB_API_KEY", SecretStr("fixture"))
    monkeypatch.setattr(hub, "_post", AsyncMock(return_value=True))
    monkeypatch.setattr(hub.asyncio, "sleep", AsyncMock())
    volume = AsyncMock(return_value=True)
    monkeypatch.setattr(hub, "set_volume", volume)
    monkeypatch.setattr(hub, "room_snapshot", AsyncMock(return_value={"volume": 0}))
    await hub.run_last_call()
    volume.assert_not_called()
    monkeypatch.setattr(hub, "room_snapshot", AsyncMock(side_effect=[
        {"volume": 15}, {"volume": 15}, {"volume": 4},
    ]))
    await hub.run_last_call()
    volume.assert_awaited_once_with(14)
