# Home Bar — Project Spec

> A personal bar management app for tracking liquor inventory, browsing cocktail recipes, and hosting guests with a live ordering system — integrated with Home Hub for smart home ambiance control.

## Vision

Home Bar is a standalone web app that turns your home bar into an organized, guest-ready experience. Know exactly what bottles you have, what cocktails you can make right now, and let guests order drinks from their phones during a party. Built as a companion to Home Hub — when you're hosting, the bar app and smart home work together to set the mood with lighting, music, and scenes.

## Current State

**Phase 1 — Complete.** Inventory, recipes, ingredient hierarchy, CocktailDB import.
**Phase 2 — Complete.** Suggestion engine, party mode, guest ordering, UI redesign.
**Phase 3 — Complete.** Home Hub dashboard widget, cocktail lighting, music, social mode webhook, Last Call.

The app is fully functional and running on the LAN at port 8001. Home Hub integration is live — the dashboard shows a bar widget, and party mode triggers smart home controls.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.13, FastAPI, uvicorn |
| Frontend | React 18, Vite, TypeScript |
| Database | SQLite + aiosqlite + SQLAlchemy 2.0 ORM |
| External APIs | TheCocktailDB, Open Food Facts (barcode scanning) |
| Styling | Tailwind CSS |
| Typography | Playfair Display (headings) + Inter (body) |
| Design | Dark theme, gold accent (#d4af37), glass-card components |
| Hosting | LAN-only at port 8001 |
| Integration | Home Hub (REST API — Hue lights, Sonos audio, automation modes) |

## Features (Built)

### Inventory Management
- Bottle tracking with name, brand, ingredient type, volume, cost
- Barcode scanning via Open Food Facts API for quick entry
- Percentage-based stock slider (0-100%)
- Low-stock alerts with per-bottle threshold
- Auto-matching ingredient type from bottle name
- Per-bottle tasting notes (inline edit on bottle cards)
- Soft delete (preserves recipe linkage)

### Cocktail Recipes
- 426 recipes imported from TheCocktailDB with measurement normalization
- Custom recipe creation with ingredients, instructions, glass type
- Search and filter by name, category, base spirit, availability, favorites
- Large editorial cards with full-bleed images
- Enriched detail page: flavor profiles, availability dots, numbered steps, similar cocktails, cocktail color tinting, batch scaling
- `times_made` counter auto-increments when an order is delivered (powers sorting + future leaderboards)

### Ingredient System (Hierarchical)
- 223 seeded ingredients in a tree hierarchy (Spirits > Whiskey > Bourbon > Maker's Mark)
- Parent matching: recipe calls for "Bourbon", any child bottle matches
- 22 substitution pairs: "No Campari? Try Aperol"
- Name-variant matching: "Fresh Lemon Juice" ↔ "Lemon Juice"
- Auto-seeded on bottle creation

### Suggestion Engine ("What Can I Make?")
- Hierarchy-aware inventory matching with ancestor traversal
- Tolerance slider: exact match, missing 1, missing 2
- Shopping maximizer: "Buy Dry Vermouth → unlock 12 recipes"
- Random "Surprise Me" button
- Batch scaling: +/- servings with scaled amounts
- **Cocktail of the Day**: auto-featured daily pick, weighted toward less-made recipes, shown on Discover page and Guest Menu (stable per calendar day, persisted in `app_settings`)

### Guest Ordering (Party Mode)
- Party mode activation with session naming and menu curation
- Guest menu at /menu — standalone mobile-first page, no auth required
- Order queue: Pending → Making → Ready → Delivered with state machine
- Live polling (5s) for both guest status tracking and host kanban
- Stock deduction (~3% per bottle) on order completion — matches bottles anywhere in the recipe ingredient's lineage (self, ancestors, descendants)
- Party analytics: drinks served, unique guests, most popular, peak hour
- Party history with past session stats
- QR code for guest menu URL
- Venmo tip jar on guest menu

### Bartender Mode
- Chrome-less `/bartender` route outside the host Layout — full iPad viewport, no nav
- Focus view on one order at a time: oldest `making` → oldest `ready` → oldest `pending`
- Auto-advances to the next order on delivery
- Parsed numbered steps, ingredient list with scaled amounts, recipe-color-tinted UI
- Big 72px action buttons: Start Making → Mark Ready → Delivered (+stock deduction)
- Inline step timers: shake/stir/blend/muddle keywords trigger an in-step countdown pill (default durations 15/30/20/10 s, overridden by explicit "for N seconds" in the step text)
- Circular SVG progress ring, two-tone Web Audio API beep on completion, long-press to reset
- Timer completion auto-checks the step as done
- "Up Next" strip on the right previews the next queued orders
- Nav link appears next to Orders while party mode is active

### Home Hub Integration
- `/api/status` endpoint polled by Home Hub every 10 minutes
- Dashboard widget showing bottle count, makeable cocktails, party status, cocktail suggestion
- Iframe modal to open full bar app from Home Hub dashboard
- **Cocktail color scenes**: Hue lights shift to match the drink's color when making starts
- **Music mood matching**: Sonos plays "Cocktail Hour" playlist when party activates
- **Social mode webhook**: Home Hub entering "social" mode auto-activates bar party mode
- **Last Call automation**: 15-minute fade — lights gradually dim and warm, music volume decreases, guest menu shows "Last Call" banner, party auto-deactivates at end

## Database Schema (8 tables)

| Table | Purpose |
|-------|---------|
| `ingredients` | Hierarchical tree (223 nodes, self-referential parent_id) |
| `bottles` | Physical inventory with stock percentage |
| `recipes` | Cocktail recipes with color_hex for lighting |
| `recipe_ingredients` | Join table with structured amount + unit |
| `ingredient_substitutions` | Substitution pairs with notes |
| `party_sessions` | Party tracking with stats JSON |
| `orders` | Guest order queue with status state machine |
| `app_settings` | Key-value store (party_mode, venmo_username, last_call) |

## API Endpoints (45+)

### Core
- `GET /health` — Health check + local IP
- `GET /api/status` — Home Hub integration endpoint

### Inventory
- `GET/POST /api/bottles` — List/create bottles
- `GET/PUT/DELETE /api/bottles/{id}` — CRUD
- `PATCH /api/bottles/{id}/stock` — Quick stock adjustment
- `POST /api/bottles/scan` — Barcode lookup via Open Food Facts

### Ingredients
- `GET /api/ingredients` — List/search
- `GET /api/ingredients/tree` — Full hierarchy
- `GET/POST/PUT /api/ingredients/{id}` — CRUD

### Recipes
- `GET/POST /api/recipes` — List/create
- `GET/PUT/DELETE /api/recipes/{id}` — CRUD
- `POST /api/recipes/{id}/favorite` — Toggle favorite
- `GET /api/recipes/{id}/scale` — Batch scaling
- `GET /api/recipes/{id}/availability` — Ingredient availability check
- `GET /api/recipes/{id}/similar` — Similar cocktails

### Suggestions
- `GET /api/suggestions` — Recipes ranked by availability
- `GET /api/suggestions/random` — Random makeable cocktail
- `GET /api/suggestions/shopping-list` — Shopping maximizer
- `GET /api/suggestions/cocktail-of-the-day` — Featured daily pick (stable per day)

### Party Mode
- `GET /api/party` — Party state + session info
- `POST /api/party/activate` — Start party
- `POST /api/party/deactivate` — End party
- `POST /api/party/last-call` — 15-minute wind-down
- `GET /api/party/menu` — Recipes on party menu
- `GET /api/party/history` — Past sessions with stats
- `GET /api/party/stats` — Live analytics
- `PUT /api/party/venmo` — Update Venmo username

### Orders
- `GET/POST /api/orders` — List/create orders
- `GET /api/orders/queue` — Active orders
- `PATCH /api/orders/{id}/status` — Advance status
- `POST /api/orders/{id}/complete` — Deliver + optional stock deduction
- `DELETE /api/orders/{id}` — Cancel

### Data
- `POST /api/seed/cocktaildb` — Import from TheCocktailDB
- `GET /api/seed/cocktaildb/search` — Preview search
- `POST /api/seed/backfill-colors` — Backfill cocktail colors

## Frontend Pages

| Page | Route | Layout |
|------|-------|--------|
| Discover (What Can I Make?) | `/suggestions` | Host app |
| My Bar (Inventory) | `/inventory` | Host app |
| Recipes | `/recipes` | Host app |
| Recipe Detail | `/recipes/:slug` | Host app |
| Order Queue | `/orders` | Host app (party mode only) |
| Bartender Mode | `/bartender` | Standalone (no nav, party mode only) |
| Settings | `/settings` | Host app |
| Guest Menu | `/menu` | Standalone (no nav) |

## Architecture

```
F:/home-bar/
  run.py                           # Uvicorn launcher (port 8001)
  backend/
    main.py                        # FastAPI app, lifespan, CORS, SPA middleware
    config.py                      # pydantic-settings (LOCAL_IP, HOME_HUB_URL, etc.)
    database.py                    # Async SQLAlchemy + aiosqlite
    models.py                      # 8 ORM models
    rate_limit.py                  # slowapi
    api/
      routes/                      # 7 route modules
      schemas/                     # Pydantic request/response models
    services/
      suggestion_engine.py         # Inventory matching + shopping maximizer
      cocktaildb_service.py        # TheCocktailDB API client
      import_pipeline.py           # Measurement normalization + ingredient dedup
      barcode_service.py           # Open Food Facts integration
      inventory_service.py         # Stock management
      order_service.py             # Order state machine + stock deduction
      party_service.py             # Party sessions + analytics
      home_hub_service.py          # Hue lights + Sonos + mode control via Home Hub
      seed_data.py                 # 223 ingredient hierarchy seed
    utils/
      logger.py                    # Dual handler (console + rotating JSON)
  frontend/
    src/
      pages/                       # 7 React pages
      components/                  # Reusable components
      hooks/                       # useApi, usePartyMode, usePolling
      types/                       # TypeScript interfaces
      lib/                         # API client
  tests/                           # 186 tests (pytest + pytest-asyncio)
  docs/
    PROJECT_SPEC.md                # This file
```

## Testing

**186 tests across 14 files — all passing, ~10s runtime.**

| Layer | Files | Tests | Key Coverage |
|-------|-------|-------|-------------|
| Unit — services | 7 | 133 | suggestion_engine 80%, order_service 89%, inventory 100%, party 96% |
| API integration | 7 | 53 | All endpoint groups: CRUD, state transitions, validation errors |

**Stack:** pytest + pytest-asyncio, in-memory SQLite per test, httpx AsyncClient for API tests.

**Run:** `python -m pytest tests/ -v` or with coverage: `python -m pytest tests/ --cov=backend`

```
tests/
  conftest.py                      # Async engine, session, 6 data factory fixtures
  unit/
    test_import_pipeline.py        # normalize_measurement, infer_cocktail_color
    test_order_service.py          # State machine (10 transitions), stock deduction
    test_suggestion_engine.py      # Inventory set, tolerance, substitutions, shopping list
    test_inventory_service.py      # Stock clamping, low stock, descendant matching
    test_party_service.py          # Session lifecycle, stats, menu filtering
    test_barcode_service.py        # Volume/product parsing
    test_home_hub_service.py       # hex_to_hue_state, mocked HTTP
  api/
    conftest.py                    # httpx AsyncClient with DB override
    test_health_api.py             # /health, /api/status
    test_ingredients_api.py        # CRUD + tree + search
    test_bottles_api.py            # CRUD + stock adjust + low stock
    test_recipes_api.py            # CRUD + slug + favorite + scale + search
    test_orders_api.py             # Create, transitions, complete, cancel
    test_suggestions_api.py        # Suggestions, random, shopping list
    test_party_api.py              # Activate, deactivate, history, menu
```

## Non-Goals
- User authentication / accounts
- Precise ml tracking (percentage-based is practical)
- Recipe rating / social features
- POS / payment processing
- Mobile native app (web-first, responsive)
- Cloud hosting (LAN-only for now, Railway migration path exists)
