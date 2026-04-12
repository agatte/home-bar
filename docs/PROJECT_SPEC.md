# Home Bar — Project Spec

> A personal bar management app for tracking liquor inventory, browsing cocktail recipes, and hosting guests with a live ordering system — designed to integrate with Home Hub for smart home ambiance control.

## Vision

Home Bar is a standalone web app that turns your home bar into an organized, guest-ready experience. Know exactly what bottles you have, what cocktails you can make right now, and let guests order drinks from their phones during a party. Built as a companion to Home Hub — when you're hosting, the bar app and smart home work together to set the mood with lighting, music, and scenes.

## Goals

- **Know your bar** — Track every bottle, its stock level, and when to restock
- **Make better drinks** — Browse and search a curated recipe collection, seeded from TheCocktailDB and extended with your own
- **"What can I make?"** — Instantly see which cocktails are possible with what you have on hand
- **Host effortlessly** — Party mode lets guests browse a menu and order from their phone; you see a live queue
- **Connect to Home Hub** — Future integration triggers party lighting, music, and scenes when the bar is active

## Current State

Greenfield project. The `F:\home-bar` directory is empty. The companion Home Hub app (`C:\Users\antho\Desktop\home-hub`) is a mature FastAPI + SvelteKit smart home controller with Hue lighting, Sonos audio, automation modes, and a widget system for external apps. The plant app integration in Home Hub is the template for how Home Bar will connect.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.8+, FastAPI, uvicorn |
| Frontend | React, Vite, TypeScript |
| Database | SQLite + aiosqlite + SQLAlchemy 2.0 ORM |
| External APIs | TheCocktailDB ($10 Patreon tier), Open Food Facts (barcode scanning) |
| Styling | Tailwind CSS |
| Port | 8001 (Home Hub uses 8000) |

## Target Features

### Inventory Management

- **Bottle tracking** — Add bottles with name, spirit type, category, brand, volume, and purchase info
- **Barcode scanning** — Scan a bottle's UPC via phone camera to auto-fill name, brand, volume, and spirit type from Open Food Facts API. Manual entry as fallback.
- **Stock levels** — Percentage-based slider (0-100%) for quick "how full is this bottle" tracking
- **Low-stock alerts** — Per-bottle threshold (default 20%), dashboard highlights bottles running low
- **Soft delete** — Bottles marked inactive rather than deleted, preserving recipe linkage history

### Cocktail Recipes

- **Seeded database** — Import popular cocktails from TheCocktailDB API with one click
- **Custom recipes** — Add your own recipes with ingredients, instructions, glass type, and notes
- **Search and filter** — By name, category (classic, tiki, modern, shot, mocktail), base spirit, availability
- **Favorites** — Star recipes you make often
- **Times made counter** — Auto-incremented when an order is completed

### Ingredient System (Hierarchical)

Inspired by Bar Assistant's proven model. Ingredients are organized in a tree hierarchy rather than flat aliases:

```
Spirits > Whiskey > Bourbon > Maker's Mark
Spirits > Rum > Dark Rum > Gosling's Black Seal
Liqueurs > Orange Liqueur > Cointreau
Liqueurs > Orange Liqueur > Grand Marnier
Liqueurs > Bitter Liqueur > Campari
Liqueurs > Bitter Liqueur > Aperol (substitute)
```

- **Parent matching** — Recipe calls for "Bourbon", any child bottle (Maker's Mark, Buffalo Trace) matches
- **Substitution suggestions** — No Campari? System suggests Aperol as a substitute with a note about flavor difference
- **Auto-seeded on bottle creation** — Adding a bottle auto-maps it into the hierarchy based on spirit type
- **Manually tunable** — Override hierarchy placement for edge cases

### Suggestion Engine ("What Can I Make?")

- **Inventory matching** — Cross-references your bottles against recipe ingredients via the ingredient hierarchy
- **Tolerance slider** — Show exact matches only, or "missing 1-2 ingredients" for near-misses
- **Shopping maximizer** — "Buy Campari and unlock 12 new recipes" — ranked by recipe unlock count. The single most-loved feature in competing apps (Mixel's Maximizer).
- **Batch scaling** — Scale any recipe for party prep ("make 20 Old Fashioneds") with adjusted measurements

### Guest Ordering (Party Mode)

- **Party mode toggle** — Activates guest-facing menu with optional recipe curation
- **Guest menu** — Simplified, no-auth page guests access via shared URL or QR code
- **Order queue** — Guests enter name, pick a drink, add notes ("less sweet"). Host sees a live queue
- **Order status flow** — Pending → Making → Ready → Delivered (or Cancelled from any state)
- **Stock deduction** — Optionally deduct estimated bottle usage when an order is completed
- **Party analytics** — Track drinks made per session, most popular cocktail, peak times, total served count. Display stats on a TV/menu board during parties.
- **Tip jar** — "Tip Your Bartender" section on the guest menu with a Venmo QR code + direct link. Venmo username stored in `app_settings`, QR generated client-side. Only visible when configured and party mode is active.

### Home Hub Integration (Phase 3)

- **Status endpoint** — `/api/status` returns inventory summary, active orders, party mode state, and a random cocktail suggestion (matches Home Hub's plant app polling pattern)
- **Dashboard widget** — Home Hub polls the status endpoint and displays a bar widget on the dashboard
- **Social mode trigger** — When Home Hub enters "social" mode, it auto-activates party mode in the bar app
- **Cocktail color scenes** — Each recipe maps to a Hue color profile. Selecting/making a drink shifts bar lights to match (Negroni = warm amber, Margarita = lime green, Blue Lagoon = electric blue, Espresso Martini = warm brown). Colors stored per-recipe, with sensible defaults by spirit category.
- **Music mood matching** — Auto-switch Sonos playlists based on drink category being served (whiskey cocktails → jazz, tiki → tropical house, shots → party tracks)
- **"Last Call" automation** — One trigger kicks off a 15-minute wind-down: lights warm and dim, music volume decreases, menu shows "Last Call" banner, then lights come up to signal end of night
- **Iframe modal** — Home Hub opens the guest menu in an iframe, same pattern as the plant app

## Database Schema

### `bottles` — Physical inventory

| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | Auto-increment |
| name | String(200) | "Maker's Mark Bourbon" |
| ingredient_id | FK(ingredients.id) | Links to ingredient hierarchy node |
| brand | String(200), nullable | Optional brand |
| volume_ml | Integer | Bottle size (750, 1000, etc.) |
| current_amount_pct | Integer | 0-100 percentage remaining |
| cost | Float, nullable | Purchase price |
| purchase_date | Date, nullable | When bought |
| barcode | String(50), nullable | UPC/EAN for barcode scanning |
| notes | String(500), nullable | Tasting notes, source |
| is_active | Boolean | Default True (soft delete) |
| low_stock_threshold | Integer | Default 20 (percent) |
| created_at | DateTime(tz) | Auto |
| updated_at | DateTime(tz) | Auto |

### `recipes` — Cocktail recipes

| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | Auto-increment |
| name | String(200), unique | "Old Fashioned" |
| slug | String(200), unique | URL-safe: "old-fashioned" |
| category | String(50) | classic, tiki, modern, shot, mocktail |
| glass_type | String(50), nullable | rocks, coupe, highball, martini |
| instructions | Text | Step-by-step |
| notes | String(500), nullable | Personal notes, variations |
| image_url | String(500), nullable | From CocktailDB or custom |
| color_hex | String(7), nullable | Drink color for Hue scene mapping (e.g., "#D4820A" for Old Fashioned) |
| source | String(50) | "cocktaildb" or "custom" |
| source_id | String(50), nullable | CocktailDB ID for dedup |
| is_favorite | Boolean | Default False |
| times_made | Integer | Default 0 |
| created_at | DateTime(tz) | Auto |
| updated_at | DateTime(tz) | Auto |

### `ingredients` — Hierarchical ingredient tree

| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | Auto-increment |
| name | String(200) | "Bourbon", "Campari", "Simple Syrup" |
| parent_id | FK(ingredients.id), nullable | Parent in hierarchy (null = root category) |
| category | String(50) | spirit, liqueur, mixer, garnish, bitters, syrup, juice, other |
| description | String(500), nullable | Flavor notes, usage context |
| strength | Float, nullable | ABV percentage (e.g., 40.0 for bourbon) |
| created_at | DateTime(tz) | Auto |

The hierarchy enables smart matching: a recipe calling for "Bourbon" matches any child ingredient (Maker's Mark, Buffalo Trace). Seeded with ~250 base ingredients on first import.

### `recipe_ingredients` — Recipe-to-ingredient join

| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | Auto-increment |
| recipe_id | FK(recipes.id) | CASCADE delete |
| ingredient_id | FK(ingredients.id) | References ingredient hierarchy |
| amount | Float, nullable | Numeric amount (2.0, 0.5, etc.) |
| unit | String(30), nullable | "oz", "ml", "dash", "barspoon", "part", "splash", "top" |
| original_text | String(100), nullable | Raw text from CocktailDB import for reference |
| is_optional | Boolean | Default False (for garnishes, etc.) |
| is_garnish | Boolean | Default False |
| sort_order | Integer | Display order |

Structured `amount` + `unit` fields enable batch scaling. `original_text` preserves the raw import data for reference. Unparseable measurements (e.g., "top with") use null amount with the text in `unit`.

### `ingredient_substitutions` — Substitution suggestions

| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | Auto-increment |
| ingredient_id | FK(ingredients.id) | The ingredient being substituted |
| substitute_id | FK(ingredients.id) | What can replace it |
| notes | String(200), nullable | "Slightly sweeter", "Less bitter" |

Enables "No Campari? Try Aperol (slightly sweeter)" suggestions in recipe views and the suggestion engine.

### `orders` — Guest order queue

| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | Auto-increment |
| session_id | FK(party_sessions.id), nullable | Which party session this order belongs to |
| recipe_id | FK(recipes.id) | What they ordered |
| guest_name | String(100) | "Sarah", "Table 2" |
| status | String(20) | pending, making, ready, delivered, cancelled |
| notes | String(500), nullable | "Less sweet", "no garnish" |
| created_at | DateTime(tz) | When ordered |
| started_at | DateTime(tz), nullable | When host started making |
| completed_at | DateTime(tz), nullable | When marked done |

### `party_sessions` — Party analytics tracking

| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | Auto-increment |
| name | String(200), nullable | "Saturday Game Night", auto-generated if blank |
| started_at | DateTime(tz) | When party mode was activated |
| ended_at | DateTime(tz), nullable | When party mode was deactivated |
| menu_recipe_ids | JSON | List of recipe IDs on the party menu |
| stats | JSON | Computed on close: total_drinks, most_popular, peak_hour, unique_guests |

Enables party history and analytics. Each party mode activation creates a session; orders link back to it.

### `app_settings` — Key-value store

| Column | Type | Notes |
|--------|------|-------|
| key | String(100) PK | "party_mode", "party_menu_ids", etc. |
| value | JSON | Flexible |
| updated_at | DateTime(tz) | Auto |

## API Design

### Health & Integration

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Health check |
| GET | `/api/status` | Home Hub integration endpoint |

### Bottles (Inventory)

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/bottles` | List bottles (filter: ingredient_id, category, low_stock, search) |
| POST | `/api/bottles` | Add bottle |
| GET | `/api/bottles/{id}` | Get bottle |
| PUT | `/api/bottles/{id}` | Update bottle |
| DELETE | `/api/bottles/{id}` | Soft delete |
| PATCH | `/api/bottles/{id}/stock` | Quick stock adjustment |
| GET | `/api/bottles/low-stock` | Bottles below threshold |
| POST | `/api/bottles/scan` | Barcode lookup via Open Food Facts → auto-fill bottle fields |

### Ingredients

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/ingredients` | List/search ingredients (flat or tree view) |
| GET | `/api/ingredients/{id}` | Get ingredient with children + substitutions |
| GET | `/api/ingredients/tree` | Full hierarchy as nested JSON |
| POST | `/api/ingredients` | Add custom ingredient node |
| PUT | `/api/ingredients/{id}` | Update ingredient (name, parent, etc.) |

### Recipes

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/recipes` | List/search (filter: search, category, is_favorite, available) |
| POST | `/api/recipes` | Add custom recipe with ingredients |
| GET | `/api/recipes/{id}` | Get recipe with ingredients + availability |
| PUT | `/api/recipes/{id}` | Update recipe |
| DELETE | `/api/recipes/{id}` | Delete recipe |
| POST | `/api/recipes/{id}/favorite` | Toggle favorite |

### Suggestions

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/suggestions` | Recipes ranked by availability (param: max_missing) |
| GET | `/api/suggestions/random` | Random makeable cocktail |
| GET | `/api/suggestions/shopping-list` | Top ingredients to buy by recipe unlock count |
| GET | `/api/recipes/{id}/scale` | Batch-scaled recipe (param: servings, default 1) |

### Orders

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/orders` | List orders (filter: status) |
| POST | `/api/orders` | Guest places order |
| PATCH | `/api/orders/{id}/status` | Update order status |
| DELETE | `/api/orders/{id}` | Cancel order |
| GET | `/api/orders/queue` | Active orders (pending + making) |
| POST | `/api/orders/{id}/complete` | Mark delivered, optionally deduct stock |

### Seed / Import

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/seed/cocktaildb` | Import from TheCocktailDB (mode: popular or search) |
| GET | `/api/seed/cocktaildb/search` | Preview search before import |

### Party Mode

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/party` | Party mode state + current session |
| POST | `/api/party/activate` | Enter party mode, create session (optional menu curation) |
| POST | `/api/party/deactivate` | Exit party mode, close session, compute stats |
| GET | `/api/party/history` | Past party sessions with stats |
| GET | `/api/party/stats` | Current session analytics (most popular drink, total served, etc.) |

## Frontend Pages

| Page | Route | Purpose |
|------|-------|---------|
| Recipes | `/recipes` | Browse/search/filter recipe grid |
| Recipe Detail | `/recipes/:slug` | Full recipe with ingredient availability indicators |
| Inventory | `/inventory` | Bottle list with stock sliders, add/edit |
| What Can I Make? | `/suggestions` | Suggestion engine with tolerance slider + shopping list |
| Guest Menu | `/menu` | Guest-facing, no-auth menu for party mode |
| Order Queue | `/orders` | Host-facing kanban: Pending → Making → Ready |
| Settings | `/settings` | Seed DB, party mode config, ingredient alias management |

## Architecture Direction

- **Standalone first** — Build a fully functional app before worrying about Home Hub integration
- **Match Home Hub patterns** — Same async SQLAlchemy ORM, pydantic-settings config, structured logging, slowapi rate limiting
- **Service layer** — Business logic in `services/`, API routes are thin wrappers
- **Static serving** — FastAPI serves the React production build (same as Home Hub serves SvelteKit)
- **Widget-ready** — The `/api/status` endpoint is designed from day one, even if Home Hub integration comes later

### Project Structure

```
F:/home-bar/
  run.py                        # Uvicorn launcher
  requirements.txt
  .env
  data/                         # SQLite DB (gitignored)
  logs/                         # Rotating logs (gitignored)
  docs/
    PROJECT_SPEC.md
  backend/
    main.py                     # FastAPI app, lifespan, CORS, static mount
    config.py                   # pydantic-settings
    database.py                 # Async engine, Base, get_session()
    models.py                   # SQLAlchemy ORM models
    api/routes/
      health.py
      bottles.py
      ingredients.py
      recipes.py
      suggestions.py
      orders.py
      party.py
      seed.py
    services/
      cocktaildb_service.py     # TheCocktailDB API client + data cleanup pipeline
      barcode_service.py        # Open Food Facts barcode lookup
      suggestion_engine.py      # Inventory-to-recipe matching via ingredient hierarchy
      inventory_service.py      # Stock management
      order_service.py          # Order queue + party session logic
      import_pipeline.py        # Measurement normalization, ingredient dedup, hierarchy mapping
  frontend/
    package.json
    vite.config.ts
    src/
      pages/                    # React pages
      components/               # Shared components
      hooks/                    # Custom hooks (useApi, etc.)
      types/                    # TypeScript interfaces
```

## Data Import Strategy

TheCocktailDB has 426 free-tier recipes but significant data quality issues (345 measurement formats, 31 duplicate ingredient variants, 6.5% missing measurements). The $10 Patreon tier unlocks multi-ingredient filtering and full database access.

**Import pipeline** (`import_pipeline.py`):
1. Fetch all recipes from TheCocktailDB API
2. Normalize measurements: parse "1 1/2 oz" → `{amount: 1.5, unit: "oz"}`, handle edge cases ("dash", "top with", "rinse glass")
3. Deduplicate ingredients: case-insensitive matching, merge "Lemon juice" / "Lemon Juice" / "lemon juice"
4. Map ingredient strings to hierarchical nodes (seeded with ~250 base ingredients from Bar Assistant's open dataset)
5. Flag unparseable entries for manual review
6. Store locally — the app owns its data, not dependent on the API at runtime

## Roadmap

### Phase 1: Foundation + Inventory + Recipes

- Project scaffold (FastAPI, React, SQLite, config, logging)
- Database models: ingredients, bottles, recipes, recipe_ingredients, ingredient_substitutions, app_settings
- Ingredient hierarchy: seed ~250 base ingredients, tree CRUD API
- Bottles CRUD API + React inventory page with stock slider
- Barcode scanning: Open Food Facts integration for quick bottle entry
- Recipes CRUD API + React recipe browser with search/filter
- TheCocktailDB import pipeline with measurement normalization and ingredient dedup
- Health endpoint
- **Deliverable**: Browse cleaned/seeded recipes, manage bottle inventory with barcode scanning, hierarchical ingredient system

### Phase 2: Suggestions + Guest Mode + Analytics

- Suggestion engine: hierarchy-aware inventory matching, ranking by availability
- Shopping maximizer: "buy X, unlock Y recipes"
- Batch scaling for recipes
- "What Can I Make?" page with tolerance slider + substitution suggestions
- Party sessions model + order service with status state machine
- Party mode activation with menu curation
- Guest menu page (shareable URL, no auth)
- Order queue page (host kanban view)
- Stock deduction on order completion
- Party analytics: drinks served, most popular, peak times, session history
- **Deliverable**: Full working bar app with smart suggestions, guest ordering, and party analytics

### Phase 3: Home Hub Integration

- `/api/status` endpoint (plant app polling pattern)
- Home Hub `BarAppService` (mirrors `PlantAppService`)
- Dashboard widget in Home Hub
- Cocktail color scenes: recipe `color_hex` → Hue light profiles on drink selection
- Music mood matching: drink category → Sonos playlist auto-switch
- Social mode webhook: Home Hub → bar app party mode activation
- "Last Call" automation: timed wind-down sequence for lights + music
- Iframe modal for guest menu in Home Hub dashboard
- **Deliverable**: Bar app is a first-class Home Hub citizen with cocktail-matched lighting, mood music, and automated party flow

## Non-Goals

- **User authentication / accounts** — This is a personal home app, not a SaaS product. Guest menu is intentionally open.
- **Precise ml tracking** — Percentage-based stock is practical; measuring exact ml in a bottle is not.
- **Recipe rating / social features** — No reviews, comments, or sharing. This isn't a cocktail social network.
- **POS / payment** — No checkout, tabs, or payment processing. You're making drinks for friends, not running a bar.
- **Mobile native app** — Web-first, responsive design. No React Native or Flutter.

## Competitive Differentiators

No existing cocktail app offers what Home Bar provides:

| Feature | Home Bar | Mixel | Cocktail Flow | Bar Assistant (OSS) |
|---------|----------|-------|---------------|---------------------|
| Guest ordering / party mode | Yes | No | No | No |
| Smart home integration (lights + music) | Yes | No | No | No |
| Cocktail-matched lighting | Yes | No | No | No |
| Party analytics | Yes | No | No | No |
| Web-first, self-hosted, no subscription | Yes | No | No | Yes |
| Hierarchical ingredients + substitutions | Yes | No | No | Yes |
| Barcode scanning | Yes | No | No | No |
| Batch scaling | Yes | No | No | Yes |

## Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Percentage-based stock | Quick glance gives "about 75% full" — measuring exact ml is impractical |
| Hierarchical ingredient tree | Cocktail naming is messy ("bourbon" vs "Maker's Mark", "orange liqueur" vs "Cointreau"). Tree hierarchy enables parent matching + substitution suggestions. Proven by Bar Assistant. |
| Structured amount + unit | Enables batch scaling. TheCocktailDB data is parsed and normalized on import. Unparseable values preserved in `original_text`. |
| Clean import pipeline | TheCocktailDB has 345 measurement format variations and 31 duplicate ingredients. One-time import normalizes everything; app owns data locally. |
| No auth | Personal app. Guest menu intentionally open. PIN gate possible later via app_settings |
| SQLite | Matches Home Hub. Single-user, no concurrent write contention. Migration to PostgreSQL is clean via SQLAlchemy |
| Port 8001 | Avoids collision with Home Hub on 8000 |
| CocktailDB $10 Patreon | Multi-ingredient filtering and full database access (600+ vs 426 recipes). One-time cost. |
