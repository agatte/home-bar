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

## Track pantry ingredients

In **My Bar → Add item**, use **On hand** for basics like sugar when the exact amount does not matter. For fruit, choose **Count**. Weight uses grams and liquids use milliliters. Existing entries keep their old measurements until edited. If a tracked ingredient is also checked in **Settings → Household staples**, uncheck it there to enable deductions.

**Party Mode → Almost ready** lists drinks missing one ingredient. **Discover → Shopping list** ranks those ingredients by how many recipes they could unlock. Review alternatives before adding them to a custom menu.

## Host with HomeHub

1. For a quick party, open **Settings → Party Mode**. Review **Ready to make** and tap **Start Party**. Use **Customize menu** to include adjusted swaps or drinks you have checked manually. Water and ice are automatic. Choose other basics under **Settings → Household staples**. For a planned event, choose **Host a party** or send the guest count from HomeHub Household. Adjust servings, check shopping, **Save plan** and then **Start this menu**. Saving alone leaves ordering closed.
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
