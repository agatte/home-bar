"""Run after the frontend build with Python Playwright and Edge. All requests are synthetic."""

from pathlib import Path

from playwright.sync_api import expect, sync_playwright

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


def exercise(browser, width, height):
    page = browser.new_page(
        viewport={"width": width, "height": height}, has_touch=width < 800
    )
    writes = []
    bottle = dict(
        id=1,
        name="Test gin",
        ingredient_id=2,
        ingredient_name="Gin",
        volume_ml=750,
        current_amount_pct=60,
        low_stock_threshold=20,
    )

    def route(r):
        url = r.request.url
        if not url.startswith("http://bar.test/"):
            return r.abort()
        path = url.split("bar.test/")[1]
        if path.startswith("assets/"):
            return r.fulfill(path=DIST / path)
        if path == "inventory":
            return r.fulfill(path=DIST / "index.html")
        if r.request.method != "GET":
            writes.append((r.request.method, path))
            if len(writes) == 1:
                return r.fulfill(status=503, json={"detail": "Try again"})
        if path == "api/bottles/":
            return r.fulfill(json={"bottles": [bottle] if not writes else []})
        if path == "api/ingredients/tree":
            return r.fulfill(
                json={"tree": [
                    {"id": 2, "name": "Gin", "category": "spirit"},
                    {"id": 3, "name": "Sugar", "category": "other", "suggested_unit": "on_hand"},
                    {"id": 4, "name": "Banana", "category": "other", "suggested_unit": "count"},
                ]}
            )
        r.fulfill(json={"active": False})

    page.route("**/*", route)
    page.goto("http://bar.test/inventory")
    page.locator(".shelf-item").click()
    dialog = page.get_by_role("dialog")
    remove = dialog.get_by_role("button", name="Remove from My Bar")
    name = dialog.get_by_label("Item name")
    name.fill("Draft edit")
    name.press("Enter")
    expect(dialog.get_by_label("Brand")).to_be_focused()
    fields = dialog.locator("#bottle-fields")
    assert fields.evaluate("d => getComputedStyle(d).overscrollBehaviorY") == "none"
    page.set_viewport_size({"width": width, "height": height - 110})
    fields.evaluate("d => d.scrollTop = 0")
    top = remove.bounding_box()["y"]
    save = dialog.get_by_text("Save changes")
    bottom = save.bounding_box()["y"]
    assert top - dialog.bounding_box()["y"] >= 15
    fields.evaluate("d => d.scrollTop = d.scrollHeight")
    assert (remove.bounding_box()["y"], save.bounding_box()["y"]) == (top, bottom)
    expect(remove).to_be_in_viewport(ratio=1)
    expect(dialog.get_by_text("Save changes")).to_be_in_viewport(ratio=1)
    assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth")
    assert (
        page.evaluate("getComputedStyle(document.documentElement).overflowY")
        == "hidden"
    )
    remove.click()
    expect(dialog.get_by_text("Keep item")).to_be_focused()
    page.keyboard.press("Escape")
    expect(remove).to_be_focused()
    expect(name).to_have_value("Draft edit")
    remove.click()
    dialog.get_by_text("Keep item").click()
    assert not writes
    remove.click()
    dialog.get_by_text("Confirm removal").click()
    expect(dialog.get_by_role("alert")).to_have_text("Try again")
    dialog.get_by_text("Confirm removal").click()
    expect(dialog).to_have_count(0)
    assert writes == [("DELETE", "api/bottles/1")] * 2
    assert (
        page.evaluate("getComputedStyle(document.documentElement).overflowY")
        != "hidden"
    )
    for item, unit in (("Sugar", "on_hand"), ("Banana", "count")):
        page.get_by_role("button", name="+ Add item").click()
        dialog.get_by_label("Find an ingredient").fill(item)
        dialog.locator(".ingredient-choice").filter(has_text=item).first.click()
        expect(dialog.get_by_label("Track by")).to_have_value(unit)
        if item == "Banana":
            expect(dialog.get_by_text("Fresh › Banana", exact=True).last).to_be_visible()
        expect(dialog.get_by_label("Size (ml)")).to_have_count(0)
        if unit == "count":
            dialog.get_by_label("How many are left?").fill("3")
        assert dialog.evaluate("d => d.scrollWidth <= d.clientWidth")
        with page.expect_request(lambda r: r.method == "POST") as request:
            dialog.get_by_role("button", name="Add to My Bar").click()
        payload = request.value.post_data_json
        assert payload["stock_unit"] == unit and "volume_ml" not in payload
        assert payload.get("quantity") == (3 if unit == "count" else None)
        expect(dialog).to_have_count(0)
    page.close()
    print("Passed", width, height)


if __name__ == "__main__":
    with sync_playwright() as playwright:
        edge = playwright.chromium.launch(channel="msedge")
        for size in [(320, 568), (390, 844), (740, 420), (1366, 900)]:
            exercise(edge, *size)
        edge.close()
