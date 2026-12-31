"""Run with Python Playwright and Edge after building the frontend. Use synthetic data only."""

from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
recipes = [
    dict(
        id=i,
        ready=i <= 2,
        one_away=10 if i == 4 else None,
        availability="ready" if i <= 2 else "swap" if i == 3 else "missing",
        reasons=[] if i <= 2 else ["Use rich syrup"] if i == 3 else ["Grapefruit not stocked"],
        name="Lemonade" if i == 1 else f"Grapefruit and honey fizz {i}",
        slug=f"fizz-{i}",
        category="mocktail",
        glass_type="Rocks",
        flavors=["Citrus", "Refreshing"],
        ingredients=[],
        instructions="Stir gently.",
        is_favorite=False,
        color_hex="#ffab44",
    )
    for i in range(1, 61)
]
data = dict(
    orders=[],
    home_hub_available=True,
    truly_missing_count=0,
    active=False,
    items=[],
    sessions=[],
    ingredients=[],
    recipes=recipes,
    total=len(recipes),
    plan=None,
    tree=[],
    bottles=[],
    suggestions=[
        dict(
            recipe=r,
            availability=r["availability"], reasons=r["reasons"],
            ingredient_names=["Lime"],
            shared_flavors=[],
            truly_missing_count=0,
            rare_required_count=0,
            ignored_required_count=0,
            missing_ingredients=[],
        )
        for r in recipes
    ],
)


pantry = {"items": [{"name": "Sugar", "enabled": False}]}


def route(r):
    u = urlsplit(r.request.url)
    if u.hostname != "bar.test":
        return r.abort()
    if u.path.startswith("/assets/"):
        return r.fulfill(path=dist / u.path[1:])
    if u.path.startswith("/api/") or u.path == "/health":
        value = data
        if u.path == "/api/party/plan/preview":
            drinks = r.request.post_data_json["drinks"]
            value = dict(servings={d["id"]: 1 for d in drinks}, total=len(drinks),
                         manual=[], incomplete=[], ingredients=[dict(
                             id=10, name="Grapefruit juice", need=80, short=80, unit="ml",
                             package={"size": 500, "count": 1}, drinks=[recipes[3]["name"]]
                         )] if any(d["id"] == 4 for d in drinks) else [])
        if u.path == "/api/party/plan" and r.request.method == "PUT":
            value = data["plan"] = dict(r.request.post_data_json, version=1)
        if u.path == "/api/preferences/staples":
            if r.request.method == "PUT":
                pantry["items"][0]["enabled"] = "Sugar" in r.request.post_data_json
            value = pantry
        if u.path.startswith("/api/recipes/fizz-"):
            value = recipes[0]
        if u.path.endswith("/similar"):
            value = {"recipes": []}
        if u.path.endswith("/menu"):
            value = dict(active=True, session_id=3, name="Summer", recipes=recipes)
        return r.fulfill(json=value)
    r.fulfill(path=dist / "index.html")


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="msedge")
    p = browser.new_page(
        has_touch=True, is_mobile=True, viewport=dict(width=320, height=620)
    )
    p.set_default_timeout(4000)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.route("**/*", route)
    for path in [
        "suggestions",
        "recipes",
        "recipes/fizz-1",
        "inventory",
        "settings",
        "plan",
        "menu",
        "orders",
        "bartender",
    ]:
        p.goto("http://bar.test/" + path)
        p.wait_for_load_state("networkidle")
        for w in [320, 390, 740, 844]:
            p.set_viewport_size(dict(width=w, height=620 if w < 500 else 375))
            assert p.evaluate("document.body.scrollWidth <= innerWidth"), (path, w)
            small = p.evaluate("""() => [...document.querySelectorAll('button,a,input,select,textarea')].filter(el=>{
              const b=el.getBoundingClientRect()
              if(!b.width || el.type==='checkbox')return false
              return b.height<44 || b.width<44 || (el.matches('input,select,textarea') && parseFloat(getComputedStyle(el).fontSize)<16)
            }).map(el=>el.innerText||el.tagName)""")
            assert not small, (path, w, small[:3])
        assert not errors, (path, errors)
    for path in ["suggestions", "recipes"]:
        p.set_viewport_size(dict(width=390, height=700))
        p.goto("http://bar.test/" + path)
        items = p.locator(".drink-link")
        item = items.nth(30)
        item.wait_for()
        item.evaluate("el=>el.scrollIntoView({block:'center'})")
        before = p.evaluate("scrollY")
        item.tap()
        p.get_by_text("← Back to", exact=False).tap()
        item.wait_for()
        p.wait_for_function("y=>Math.abs(scrollY-y)<10", arg=before, timeout=3000)
        p.locator("nav [aria-current]").tap()
        assert p.evaluate("scrollY") == 0
        p.evaluate("window.scrollTo(0,document.body.scrollHeight)")
        assert (
            items.last.bounding_box()["y"] + items.last.bounding_box()["height"]
            < p.locator("nav").bounding_box()["y"]
        )
    searches = []
    p.on(
        "request",
        lambda r: (
            searches.append(r.url)
            if "/api/recipes/?" in r.url and "search=" in r.url
            else None
        ),
    )
    box = p.get_by_role("searchbox")
    box.fill("f")
    box.fill("fi")
    box.fill("fizz")
    p.locator(".drink-link").first.wait_for()
    assert len(searches) == 1 and "search=fizz" in searches[0], searches
    assert box.evaluate(
        "e=>getComputedStyle(e).outlineStyle==='none' && getComputedStyle(e.parentElement).outlineStyle==='solid'"
    )
    for width in (320, 390, 1366):
        p.set_viewport_size(dict(width=width, height=740))
        data["plan"] = None
        p.goto("http://bar.test/settings")
        p.locator(".bar-settings").get_by_text("Host a party").click()
        p.get_by_label("Party name").press("Enter")
        expect(p.get_by_label("Guests", exact=True)).to_be_focused()
        expect(p.locator(".plan-drink")).to_have_count(2)
        expect(p.get_by_label("Drinks per guest")).to_have_count(0)
        p.get_by_text("Deselect all").click()
        expect(p.get_by_role("button", name="Start party")).to_be_disabled()
        p.get_by_text("Select all ready (2)").click()
        p.get_by_text("Almost ready · 1").click()
        expect(p.get_by_text("Grapefruit not stocked").first).to_be_visible()
        p.get_by_role("button", name="Add Grapefruit and honey fizz 4", exact=True).click()
        expect(p.get_by_text("1 × 500 ml bottle")).to_be_visible()
        p.get_by_text("Browse all recipes").click()
        expect(p.get_by_text("Use rich syrup")).to_be_visible()
        p.get_by_label("Estimate supplies").check()
        p.get_by_label("Lemonade servings").fill("5")
        p.get_by_text("Save for later").click()
        expect(p.get_by_text("Party saved")).to_be_visible()
        assert data["plan"]["drinks"][0]["servings"] == 5
        p.reload()
        p.get_by_text("Refresh from inventory").click()
        expect(p.locator(".plan-drink")).to_have_count(3)
        expect(p.get_by_label("Lemonade servings")).to_have_value("5")
        assert p.evaluate("document.body.scrollWidth <= innerWidth")
        p.get_by_role("button", name="Start party").click()
        expect(p.get_by_text("Include missing drinks and open")).to_be_enabled()
        p.get_by_text("Back to plan").click()
        p.goto("http://bar.test/settings")
        sugar = p.get_by_role("checkbox", name="Sugar", exact=True)
        was_checked = sugar.is_checked()
        with p.expect_request(lambda r: r.method == "PUT" and r.url.endswith("/staples")) as req:
            sugar.press("Space")
        assert req.value.post_data_json == ([] if was_checked else ["Sugar"])
        expect(sugar).to_be_checked(checked=not was_checked)
        tip = p.get_by_label("Tip username")
        tip.fill("Example")
        with p.expect_request("**/api/party/venmo") as req:
            tip.press("Enter")
        assert req.value.post_data_json == {"username": "Example"}
        expect(p.locator(".glass-card .tip-feedback")).to_have_text("Saved")
        p.goto("http://bar.test/recipes/fizz-1")
        plus = p.get_by_label("More servings")
        p.locator(".batch-status").get_by_text(
            "No required ingredients listed"
        ).wait_for()
        plus.evaluate("e=>e.scrollIntoView({block:'center'})")
        pos = plus.bounding_box()
        held = []
        p.route("**/availability?servings=2", lambda r: held.append(r))
        plus.tap()
        expect(p.locator(".batch-status")).to_have_text("Checking stock…")
        assert plus.bounding_box() == pos
        held[0].fulfill(json={"ingredients": [], "truly_missing_count": 1})
        expect(p.locator(".batch-status")).to_contain_text("1 short for 2 servings")
        assert plus.bounding_box() == pos
        p.unroute("**/availability?servings=2")
    data.update(active=True, session=dict(
        id=3, name="Summer garden night", started_at="2026-01-01T12:00:00Z",
        order_counts=dict(pending=2, making=1, ready=1, delivered=3), ordering_guests=4,
    ))
    for width in (320, 390, 844, 1366):
        p.set_viewport_size(dict(width=width, height=740))
        for path in ("plan", "settings"):
            p.goto("https://bar.test:8444/" + path)
            invite = p.get_by_role("link", name="Invite guests")
            expect(invite).to_have_attribute(
                "href", "https://bar.test:8443/quiet-atlas/household?invite=wifi#household-guests"
            )
            expect(invite).to_have_attribute("referrerpolicy", "strict-origin")
            expect(invite).to_have_attribute("rel", "noopener")
            assert invite.bounding_box()["height"] >= 44
            assert p.evaluate("document.body.scrollWidth <= innerWidth")
            if path == "settings":
                expect(p.get_by_label("Guest menu URL")).to_be_hidden()
                p.locator(".direct-menu summary").press("Enter")
                expect(p.get_by_label("Guest menu URL")).to_be_visible()
        p.goto("http://bar.test/bartender")
        expect(p.get_by_role("link", name="Hosting")).to_have_attribute("href", "/plan")
    p.goto("http://bar.test/outdated-bookmark")
    expect(p).to_have_url("http://bar.test/suggestions")
    p.keyboard.press("Tab")
    expect(p.get_by_text("Skip to content")).to_be_focused()
    p.keyboard.press("Enter")
    expect(p.locator("#bar-content")).to_be_focused()
    p.route("**/api/party/menu", lambda r: r.fulfill(json=dict(
        active=True, session_id=3, name="Summer", recipes=recipes, last_call=True,
    )))
    p.route("**/api/orders/7/progress", lambda r: r.fulfill(json=dict(
        id=7, session_id=3, recipe_name="Lemonade", status="making",
    )))
    p.evaluate("sessionStorage.setItem('homebar.ticket.3','7')")
    p.goto("http://bar.test/menu")
    expect(p.get_by_text("Being made")).to_be_visible()
    expect(p.locator(".bar-winding-down")).to_contain_text("Check your ticket")
    p.route("**/api/party/menu", lambda r: r.fulfill(json=dict(active=False)))
    expect(p.get_by_text("The bar is closed")).to_be_visible(timeout=10000)
    expect(p.get_by_text("Thanks for joining us!", exact=False)).to_be_visible()
    p.reload()
    expect(p.get_by_text("Ordering will be available", exact=False)).to_be_visible()
    assert not errors, errors
    browser.close()
    print("Mobile routes, control sizes, list returns and bottom clearance passed.")
