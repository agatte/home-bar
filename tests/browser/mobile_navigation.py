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
        p.goto("http://bar.test/plan")
        p.get_by_label("Party name").press("Enter")
        for label in ["Guests", "Drinks per guest", "Find drinks"]:
            expect(p.get_by_label(label, exact=True)).to_be_focused()
            if label != "Find drinks":
                p.keyboard.press("Enter")
        p.goto("http://bar.test/settings")
        expect(p.locator(".menu-options label")).to_have_count(2)
        p.get_by_role("button", name="Almost ready · 1").click()
        expect(p.locator(".menu-options label")).to_have_count(1)
        expect(p.get_by_text("Grapefruit not stocked")).to_be_visible()
        p.get_by_role("button", name="Ready · 2", exact=True).click()
        p.get_by_text("Customize menu").click()
        expect(p.locator(".menu-options input:checked")).to_have_count(2)
        p.get_by_role("button", name="With swaps · 1").click()
        expect(p.get_by_text("Use rich syrup")).to_be_visible()
        p.locator(".menu-options input").check()
        expect(p.get_by_text("Custom menu · 3")).to_be_visible()
        p.get_by_text("Clear selection").click()
        expect(p.get_by_role("button", name="Start Party")).to_be_disabled()
        p.get_by_text("Use ready drinks").click()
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
    assert not errors, errors
    browser.close()
    print("Mobile routes, control sizes, list returns and bottom clearance passed.")
