# Home Bar

Home Bar is a personal, local-network bar manager. Discover cocktails from your inventory, curate a phone menu, take orders and work through a queue with timed recipe steps. It runs as a standalone FastAPI service with a React frontend and a SQLite database. HomeHub can display a summary and start a party.

## Start here

| To find | Read |
| --- | --- |
| What works, data model and routes | [Project spec](docs/PROJECT_SPEC.md) |
| Priorities and how to verify each item | [Execution map](docs/EXECUTION_MAP.md) |
| Design options and proposed build order | [Design roadmap](docs/DESIGN_ROADMAP.md) · [Interactive mockups](docs/design/preview.html) |
| Decisions and evidence | [Development journal](docs/DEVELOPMENT_JOURNAL.md) |
| Product ideas awaiting a decision | [Future development](docs/FUTURE_DEVELOPMENT.md) |
| How to work on this repository | [Contributor instructions](AGENTS.md) |

This repository is **public**. The deployed app is for a trusted LAN. Keep real configuration, inventory, guest records, logs, screenshots and backups private. Do not expose the host app or its API to the internet or guest network.

## Local development

Use Python 3.12 or 3.13 and Node 24. From a fresh checkout create a virtual environment with `python -m venv .venv` and activate it. Use `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on Linux.

1. Install the backend with `python -m pip install -r requirements.txt`.
2. In `frontend/`, use `npm ci` for a fresh dependency directory. Reuse working dependencies in an existing checkout.
3. Leave HomeHub disconnected during development. Settings default to local operation. The optional `.env` uses the names in [.env.example](.env.example).
4. Run `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001` from the root. It creates the database and seeds ingredients. Use the import in Settings for recipes on a new installation.
5. In a second terminal run `npm run dev` from `frontend/` and open [the local app](http://localhost:5173). Vite forwards API and health calls to the backend.

The database is `data/home_bar.db` inside each installation. A root-level database is unused. Never replace the deployed database with a workstation copy.

## Install Home Bar on a phone or desktop

Home Bar stays on the home network. Its icon opens Discover directly. The server and home Wi-Fi must be available for live data.

1. Once local HTTPS is enabled, open **Settings → Install Home Bar** on the trusted network. Follow **Open secure Home Bar** if using the old HTTP address. Use the address that matches the trusted certificate. Stop if a certificate warning appears.
2. On iPhone or iPad use Safari → Share → Add to Home Screen. Enable Open as Web App if offered. In Edge or Chrome use **Install app** when offered or the browser install menu. On Mac, Safari also offers File → Add to Dock.
3. Launch from the new icon and check My Bar, Party Mode and the Household link. The HomeHub dashboard opens separately. Finish any active tickets before switching origins. Browser-local timers and drafts can remain in the old browser.

### Local HTTPS setup for the owner-run release

- Keep HomeHub using the existing Home Bar HTTP endpoint on port 8001. Keep the HomeHub dashboard on 8443. No changes to HomeHub, guest Wi-Fi, publishing, DNS or external hosting are needed.
- Use a trusted server certificate with the specific home LAN IPv4 in its IP subject alternative names. A certificate already issued for that address can cover a different port if its use by this service is approved. The Home Bar service account must already have access to the certificate and key. Keep them outside the repository. Do not copy other application settings, relax key permissions or disable certificate checks.
- In Home Bar’s private server environment set `BAR_TLS_HOST` to that IPv4, `BAR_TLS_CERTFILE` to the absolute certificate chain path and `BAR_TLS_KEYFILE` to the absolute unencrypted key path. `BAR_TLS_PORT` defaults to 8444. Limit both Home Bar ports to trusted devices. Do not forward them publicly or allow guest access. The new socket has the same host controls as HTTP.
- Follow the release checks below between parties. The optional listener uses the same application process as HTTP. One worker runs without development reload. Missing or invalid TLS configuration or a busy port can prevent startup. To recover, revert only the new environment settings and restart Home Bar. Keep the database in place.
- Check the install link on a trusted phone and desktop, then verify the manifest, launch, offline message and reconnect. The HTTP app still works when TLS is unconfigured. For a local regression check after building, run `python tests/browser/install.py` with Edge and Python Playwright installed.

## Track pantry ingredients

In **My Bar → Add item**, use **On hand** for basics like sugar when the exact amount does not matter. For fruit, choose **Count**. Weight uses grams and liquids use milliliters. Existing entries keep their old measurements until edited. If a tracked ingredient is also checked in **Settings → Household staples**, uncheck it there to enable deductions.

**Host a party → Almost ready** lists drinks missing one ingredient. **Discover → Shopping list** ranks those ingredients by how many recipes they could unlock. Review alternatives before adding them to a custom menu.

## Host with HomeHub

1. Open **Host a party** from the header, Discover or Settings → Party Mode. New parties start with your ready cocktails and mocktails. A saved party reopens with your choices. **New party** starts over without replacing the saved plan until you save or start.
   - Choose a name and headcount or bring the count over from HomeHub. Add drinks from **Almost ready** or **Browse all recipes**. The shopping list checks one serving of each. Turn on **Estimate supplies** to adjust the expected mix. Check package suggestions against the store’s sizes.
   - **Save for later** keeps one plan across your devices and leaves ordering closed. After shopping, update My Bar and choose **Refresh from inventory**. To include newly ready drinks choose **Select all ready**.
   - When ready, choose **Start party**, review the stock check and confirm opening. This also saves the plan. Any selected drinks with missing ingredients will be visible to guests if you include them.
2. In the signed-in HomeHub dashboard, open Household → Home bar → Start Social & open bar. Check the result. Existing lighting rules and optional music mappings apply. Play a Sonos favorite explicitly if desired.
3. Choose Invite guests via Wi-Fi. Have each guest scan the Wi-Fi code, then their own one-use invitation. Generate a new invitation for each phone. Keep the direct Home Bar link on the trusted network.
4. Guests can order, track their drink, and use the existing music and lighting controls. End Party closes ordering. Use HomeHub to change modes or end guest access separately.

Deploy Home Bar before the matching HomeHub release. The Settings shortcut assumes adjacent services on the same host with HomeHub on HTTPS port 8443 (HTTP port 8000 on loopback). Use the regular signed-in dashboard if the HTTPS hostname differs. Hosting through HomeHub needs no owner key in Home Bar.

## Check a change

Run `python -m ruff check backend tests --select F,I` and `python -m pytest -p no:cacheprovider -q` from the root. In `frontend/` run `npm run lint -- --max-warnings 0`, `node --test tests/service.test.mjs` with Node 24 and `npm run build -- --emptyOutDir=false`. [GitHub checks](.github/workflows/check.yml) repeat these checks on a fresh runner. For UI work also exercise the affected screens at phone and desktop widths with isolated data.

## Release to the existing Linux host

For the six-phase redesign use the [coordinated release checklist](docs/RELEASE.md). Start a specific plan before Social. With the stock-based menu update, Social alone opens a menu from current inventory. Earlier releases could show the entire catalogue.

1. Verify authorization, green checks, a clean server checkout and the intended `main` revision. Check `/api/status` and avoid interrupting a party. Record the old revision. Make and verify a private SQLite online backup outside the checkout.
2. In the server checkout, fetch `origin main`, compare the tested revision to `origin/main` and fast-forward with `git merge --ff-only <tested-commit>`. Preserve the server's `.env` and data.
3. The pantry tracking release adds two bottle columns at startup and updates imported recipes once. Preserve the verified pre-update checkpoint. Use `bash deploy/deploy.sh` to install dependencies, build the UI, restart only Home Bar and check health. If dependencies are already verified and unchanged, building in `frontend/` and restarting `home-bar` is sufficient. The backend caches the HTML at startup. The setup script is for first installation, not upgrades.
4. With the bar closed, run `venv/bin/python deploy/verify.py` from the server checkout. It checks the running service, planner, guest closure, app pages and entry assets. Compare the active counts with HomeHub's `/api/bar/status`. Its cache lasts ten minutes and may serve older data on failure.
5. If validation fails, retain the backup and use a reviewed corrective or revert commit. Verify database compatibility before serving an older version. Never restore over newer orders automatically.

Use one application process. The party lock and Last Call timer live in that process. An interrupted fade leaves the party open for the host. The guest link uses the browser origin and falls back to the private `LOCAL_IP` setting on loopback. For isolated Wi-Fi, use the HomeHub invitation gateway.

The separate Railway site is a different application. This repository does not deploy to Railway.
