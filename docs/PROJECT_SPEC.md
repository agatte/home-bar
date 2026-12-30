# Home Bar — Project Spec

> A personal bar management app for tracking liquor inventory, browsing cocktail recipes, and hosting guests with a live ordering system — integrated with Home Hub for smart home ambiance control.

## Vision

Home Bar is a standalone web app that turns your home bar into an organized, guest-ready experience. Know exactly what bottles you have, what cocktails you can make right now, and let guests order drinks from their phones during a party. Built as a companion to Home Hub — when you're hosting, the bar app and smart home work together to set the mood with lighting, music, and scenes.

## Current state

The standalone service runs on port 8001. HomeHub reads a summary and can request a party. Device actions depend on separate authorization. See the [journal](DEVELOPMENT_JOURNAL.md) for tested behavior and the [execution map](EXECUTION_MAP.md) for planned work. Deployment and local development follow the [README](../README.md).

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12–3.13, FastAPI, uvicorn |
| Frontend | React 19, Vite, TypeScript |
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
- Barcode lookup available through the Open Food Facts API route
- Percentage-based stock slider (0-100%)
- Low-stock alerts with per-bottle threshold
- Inline ingredient tree with separate stocked and pantry counts
- Per-bottle tasting notes (inline edit on bottle cards)
- Soft delete (preserves recipe linkage)

### Cocktail Recipes
- Recipe imports from TheCocktailDB and the curated mocktail collection
- Custom recipe creation through the API with ingredients, instructions, glass type
- Search and filter by name, category, base spirit, availability, favorites
- Large editorial cards with full-bleed images
- Enriched detail page: flavor profiles, availability dots, numbered steps, similar cocktails, cocktail color tinting, batch scaling
- `times_made` counter auto-increments when an order is delivered (powers sorting + future leaderboards)

### Ingredient System (Hierarchical)
- Seeded ingredients in a tree hierarchy (Spirits > Whiskey > Bourbon > Maker's Mark)
- Parent matching: recipe calls for "Bourbon", any child bottle matches
- Substitution pairs such as Campari and Aperol
- Name-variant matching: "Fresh Lemon Juice" ↔ "Lemon Juice"
- Ingredient hierarchy seeded at startup

### Suggestion Engine ("What Can I Make?")
- Hierarchy-aware inventory matching with ancestor traversal
- Tolerance filters: exact match, missing 1, missing 2
- Shopping maximizer: "Buy Dry Vermouth → unlock 12 recipes"
- Random "Surprise Me" button
- Batch scaling: +/- servings with scaled amounts
- **Cocktail of the Day**: auto-featured daily pick, weighted toward less-made recipes, shown on Discover page and Guest Menu (stable per calendar day, persisted in `app_settings`)

### Guest Ordering (Party Mode)
- Party mode activation with session naming and menu curation
- Standalone mobile guest menu at /menu. Orders require an active session and a drink on its menu.
- Order queue: Pending → Making → Ready → Delivered with state machine
- Live polling (5s) for both guest status tracking and host kanban
- Stock deduction (~3% per bottle) on order completion — matches bottles anywhere in the recipe ingredient's lineage (self, ancestors, descendants)
- Party analytics: drinks served, unique guests, most popular, peak hour
- Party history with past session stats
- QR code and copyable link based on the current origin. Guests need network access.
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

### HomeHub integration

- HomeHub reads `GET /api/status` and caches the summary for ten minutes. The host widget and guest page use `cocktail_suggestion` and `suggested` respectively. Both fields refer to the same pick. A failed calculation reports an unknown count.
- A bodyless `POST /api/party/activate` starts a party without echoing Social mode or replacing the music. Starting a custom menu also leaves the room and playback alone. Starting twice reuses the same session. The host ends the party.
- Home Bar uses optional server-only settings `HOME_HUB_URL` and `HOME_HUB_API_KEY` for protected controls. Keep these controls off unless the connection is approved. A configured connection does not guarantee device availability. No owner key belongs in the browser.
- Drink preparation can request Hue color. Last Call waits 15 minutes with or without device controls. Manual end cancels the timer. Restarting the service during a fade leaves the party open and clears the banner.
- HomeHub opens ordering only for an accepted host Social request. Its guest gateway reads the uncached GET /api/party/guest-menu, submits a session-bound POST /api/orders and looks up GET /api/orders/{id}/progress only for tickets from that invitation. The ticket projection excludes guest names and notes. These LAN endpoints must stay behind the gateway for isolated guests.
- Host controls and Sonos favorites stay in HomeHub. Switching lighting scenes or playing music never reopens a closed bar. Ending the party leaves the room and guest access under separate host control.
- The dashboard may open the bar in a frame or another tab. A LAN menu link does not grant access through the separate HomeHub guest gateway.

## Database Schema (8 tables)

| Table | Purpose |
|-------|---------|
| `ingredients` | Hierarchical tree (self-referential parent_id) |
| `bottles` | Physical inventory with stock percentage |
| `recipes` | Cocktail recipes with color_hex for lighting |
| `recipe_ingredients` | Join table with structured amount + unit |
| `ingredient_substitutions` | Substitution pairs with notes |
| `party_sessions` | Party tracking with stats JSON |
| `orders` | Guest order queue with status state machine |
| `app_settings` | Key-value store (party_mode, venmo_username, last_call) |

## Main API endpoints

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
- `GET/PUT /api/ingredients/{id}` — CRUD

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
- `GET /api/party/options` — All recipe names, IDs and categories for the host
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
- `POST /api/seed/mocktails` — Import the curated collection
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
home-bar/
  run.py                           # Uvicorn launcher (port 8001)
  backend/
    main.py                        # FastAPI app, lifespan, CORS, SPA middleware
    config.py                      # pydantic-settings (LOCAL_IP, HOME_HUB_URL, etc.)
    database.py                    # Async SQLAlchemy + aiosqlite
    models.py                      # 8 ORM models
    rate_limit.py                  # slowapi
    api/
      routes/                      # HTTP routes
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
      seed_data.py                 # Ingredient hierarchy seed
    utils/
      logger.py                    # Dual handler (console + rotating JSON)
  frontend/
    src/
      pages/                       # React screens
      components/                  # Reusable components
      hooks/                       # useApi, usePartyMode, usePolling
      types/                       # TypeScript interfaces
      lib/                         # API client
  tests/                           # pytest + pytest-asyncio
  docs/
    PROJECT_SPEC.md                # This file
```

## Verification

[Run the checks](../README.md#check-a-change). API tests override the database session with in-memory SQLite. The shared fixtures disconnect HomeHub. [Hosting tests](../tests/api/test_hosting.py) cover callback, queue, timer, summary, stock visibility and delivery behavior.

## Non-Goals
- User authentication / accounts
- Precise ml tracking (percentage-based is practical)
- Recipe rating / social features
- POS / payment processing
- Mobile native app (web-first, responsive)
- Cloud hosting of the LAN service
