"""Read-only release check. Run on the bar server after restarting Home Bar."""
import json
import re
from http.client import HTTPConnection
from pathlib import Path

DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


def read(path, port):
    conn = HTTPConnection("127.0.0.1", port, timeout=10)
    try:
        conn.request("GET", path)
        res = conn.getresponse()
        if res.status != 200:
            raise SystemExit(f"STOP {path} returned HTTP {res.status}")
        return res.read()
    finally:
        conn.close()


def verify(port=8001):
    if json.loads(read("/health", port)).get("status") != "healthy":
        raise SystemExit("STOP Home Bar is not healthy")
    summary = json.loads(read("/api/status", port))["bar_summary"]
    if summary.get("party_planning") is not True:
        raise SystemExit("STOP the planner is missing from the running backend")
    if summary.get("party_mode") is not False:
        raise SystemExit("STOP check the current party before continuing")
    menu = json.loads(read("/api/party/guest-menu", port))
    if menu.get("active") is not False or menu.get("recipes") != []:
        raise SystemExit("STOP check the closed guest menu")
    index = (DIST / "index.html").read_bytes()
    for route in ("/", "/plan", "/menu", "/orders", "/bartender", "/inventory", "/recipes", "/settings"):
        if read(route, port) != index:
            raise SystemExit(f"STOP {route} differs from the built page")
    assets = re.findall(r'"(/assets/[\w.-]+\.(?:js|css))"', index.decode())
    for ext in (".js", ".css"):
        if not any(asset.endswith(ext) for asset in assets):
            raise SystemExit(f"STOP no {ext} entry in build")
    manifest = json.loads(read("/manifest.webmanifest", port))
    if manifest.get("start_url") != "/suggestions" or manifest.get("display") != "standalone":
        raise SystemExit("STOP check Home Bar installation metadata")
    assets.extend(["/manifest.webmanifest", "/sw.js", "/bar-180.png", "/bar-192.png", "/bar-512.png"])
    for asset in assets:
        if read(asset, port) != (DIST / asset[1:]).read_bytes():
            raise SystemExit(f"STOP running asset differs from build at {asset}")
    print("Home Bar verified. Planner present, bar closed, routes and entry assets match.")


if __name__ == "__main__":
    verify()
