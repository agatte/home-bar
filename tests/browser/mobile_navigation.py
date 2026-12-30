"""Run with Python Playwright and Edge after building the frontend. Use synthetic data only."""

from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
recipes = [
    dict(
        id=i,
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


def route(r):
    u = urlsplit(r.request.url)
    if u.hostname != "bar.test":
        return r.abort()
    if u.path.startswith("/assets/"):
        return r.fulfill(path=dist / u.path[1:])
    if u.path.startswith("/api/") or u.path == "/health":
        value = data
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
    assert not errors, errors
    browser.close()
    print("Mobile routes, control sizes, list returns and bottom clearance passed.")
