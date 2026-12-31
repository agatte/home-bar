"""Exercise the built PWA against a synthetic localhost server in a fresh Edge profile."""
import sys
import threading
import time
import uuid
from pathlib import Path

import uvicorn
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import backend.config as cfg

cfg.settings.HOME_HUB_URL = None
cfg.settings.HOME_HUB_API_KEY = None
cfg.DATA_DIR = cfg.PROJECT_ROOT / ".audit" / uuid.uuid4().hex
cfg.DATA_DIR.mkdir(parents=True)
from backend.main import app
from deploy.verify import verify


def check(pw, origin, width):
    # Chromium blocks installability in incognito contexts. Use an isolated profile.
    context = pw.chromium.launch_persistent_context("", channel="msedge", headless=True, viewport={"width": width, "height": 740})
    page = context.new_page()
    page.set_default_timeout(8000)
    page.goto(origin + "/settings")
    expect(page.get_by_text("Install Home Bar", exact=True)).to_be_visible()
    page.wait_for_function("navigator.serviceWorker.controller != null")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    cdp = context.new_cdp_session(page)
    manifest = cdp.send("Page.getAppManifest")
    assert not manifest["errors"], manifest["errors"]
    assert manifest["url"] == origin + "/manifest.webmanifest"
    errors = cdp.send("Page.getInstallabilityErrors")["installabilityErrors"]
    assert not errors, errors
    assert page.evaluate("caches.keys()") == []
    assert page.request.get(origin + "/api/party").headers["cache-control"] == "no-store"
    assert page.request.get(origin + "/assets/absent.js").status == 404
    assert page.request.get(origin + "/sw.js").headers["cache-control"] == "no-cache"
    # Simulate the install UI without adding an OS application to the test PC.
    page.evaluate("""() => {
      const event = new Event('beforeinstallprompt', {cancelable:true});
      event.prompt = async () => window.dispatchEvent(new Event('appinstalled'));
      window.dispatchEvent(event);
    }""")
    page.get_by_role("button", name="Install app").click()
    expect(page.get_by_text("Home Bar installed", exact=True)).to_be_visible()
    page.goto(origin + "/suggestions")
    context.set_offline(True)
    expect(page.get_by_text("Offline ·", exact=False)).to_be_visible()
    page.reload()
    expect(page.get_by_text("Can’t reach your bar")).to_be_visible()
    assert page.evaluate("fetch('/api/party').then(()=>false,()=>true)")
    assert page.evaluate("caches.keys()") == []
    context.set_offline(False)
    page.get_by_text("Try again").click()
    expect(page.get_by_role("link", name="My Bar")).to_be_visible()
    page.route("**/index.html", lambda route: route.fulfill(
        content_type="text/html", body='<script type="module" src="/assets/new.js"></script>'))
    page.evaluate("window.dispatchEvent(new Event('online'))")
    expect(page.get_by_role("button", name="Reload", exact=True)).to_be_visible()
    assert page.url.endswith("/suggestions")
    page.goto(origin + "/menu")
    expect(page.locator("#root")).not_to_be_empty()
    expect(page.locator("link[rel=manifest]")).to_have_count(0)
    context.close()
    print("Installability, offline, recovery, update and guest checks passed", width)


if __name__ == "__main__":
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    try:
        for _ in range(150):
            if server.started:
                break
            time.sleep(.1)
        assert server.started
        port = server.servers[0].sockets[0].getsockname()[1]
        verify(port)
        with sync_playwright() as pw:
            for width in (390, 1366):
                check(pw, f"http://127.0.0.1:{port}", width)
    finally:
        server.should_exit = True
        thread.join(5)
