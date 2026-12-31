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
- Choose On hand, Count, Weight (g) or Volume (ml) in My Bar. Sugar defaults to On hand and fresh fruit such as bananas defaults to Count. On hand skips depletion, shortage checks and shopping until archived or changed. Settings staples apply separately to every entry of that ingredient.
- Count and weight record the remaining quantity directly. Use matching units for serving and planning, including partial items. Check mismatched units manually. Liquid stock keeps its percentage slider and bottle size.
- Startup adds stock_unit and quantity to bottles, leaving old records in ml with their saved levels. No automatic conversion of past volumes to mass or count.
- Low-stock alerts with per-bottle threshold
- My Bar lists every active item separately, including multiple bottles of the same ingredient. The editor uses a searchable ingredient tree, bottle IDs, brand, size, notes, percentage presets and low-stock alerts. Desktop has a refill panel and mobile has a shortcut to low stock.
- In the item editor, the header and Save stay visible and only the fields scroll. A separate removal confirmation names the item and focuses Keep item. Keeping it or pressing Escape returns to the draft without saving or removing anything.
- Focus rings enclose the complete search field. Enter advances within grouped fields, saves the Tip Jar, and inserts a line break in notes. Starting a party or placing an order takes an explicit action.
- On phones, leave space below the last action for the fixed navigation and device safe area. Selecting the current tab returns to the top without resetting filters. Returning from a drink to Discover or Recipes restores the list position.
- Fresh and Garnishes are subsets of pantry stock. Fresh uses category and name cues to help the host check supplies manually. It does not track expiry dates.
- Startup adds a nullable `bottles.remaining_ml` column to existing databases. Existing levels remain percentage estimates until the first measured pour. Changing the percentage or size manually resets the measured balance. Editing notes leaves it intact.
- Soft delete (preserves recipe linkage)

### Cocktail Recipes
- Recipe imports from TheCocktailDB and the curated mocktail collection
- Custom recipe creation through the API with ingredients, instructions, glass type
- Search and filter by name, category, base spirit, availability, favorites
- Compact rows and an optional photo gallery. Imported photos take priority. The host app bundles four AI-generated mocktail images for Lemonade, Shirley Temple, Virgin Mojito and Virgin Pina Colada. Other missing photos fall back to local glass illustrations.
- Shared search across Discover and Recipes matches every word against drink names, ingredients and inferred flavors. The flavor selector applies an exact label. Labels use required ingredients only and are estimates. Zero proof uses the mocktail category. Alcohol content is not independently verified.
- Favorites are shared by the bar. The host can star drinks in either list or on the detail page. Returning from a recipe preserves filters, gallery mode and list position within the app session.
- Enriched detail page: flavor profiles, availability dots, numbered steps, similar cocktails, cocktail color tinting, batch scaling
- `times_made` counter auto-increments when an order is delivered (powers sorting + future leaderboards)

### Ingredient System (Hierarchical)
- Seeded ingredients in a tree hierarchy (Spirits > Whiskey > Bourbon > Maker's Mark)
- Parent matching: recipe calls for "Bourbon", any child bottle matches
- Substitution pairs such as Campari and Aperol
- Plain water (including hot or cold water) and ice are always available. Settings → Household staples can also include sugar, brown sugar, honey and salt. Show amounts in recipes, preserve any existing records and skip staples for planning, shopping, low stock and deductions. Specialty mixers still need stock.
- Use explicit brand-to-style matches, ingredient ancestry, equivalent juice names with or without Fresh and a short list of aliases. Never match partial names. Generic alternatives and flavor changes need review.
- Prefer a full original pour. When it runs short, a complete measured 1:1 simple syrup pour can use 2:1 rich syrup at 1/1.3562 of its volume or the reverse at 1.3562, following [Difford’s sweetness comparison](https://www.diffordsguide.com/encyclopedia/3593/cocktails/2-to-1-rich-sugar-syrup-versus-1-to-1-simple-syrup). The ratio is approximate. Show the adjustment in prep, count the selected syrup in planning and deduct that pour on service.
- Measured alternatives use house estimates. Substitute bourbon for blended whiskey at the same volume. For juice-only lines allow 30 ml per lemon or 22.5 ml per lime. A teaspoon or small cube of sugar counts as about 4 g, with 1.6 ml of regular syrup per gram. Espresso for coffee and orange bitters for aromatic bitters require a manual check. Swaps stay off automatic menus.
- On first startup after the upgrade, repair imported fractional juice quantities and required muddled ingredients. Skip custom recipes and preserve duplicate names. Add six house recipes through the existing importer, including a [Gold Rush](https://www.liquor.com/recipes/gold-rush/) with honey syrup mixed during prep.
- Ingredient hierarchy seeded at startup

### Local installation

- The host manifest uses a stable root ID, standalone display and Discover start URL. The host offers installation in Settings on secure origins. The trusted-device guest menu omits the manifest and install controls. The HomeHub guest gateway stays separate.
- Keep port 8001 for HomeHub and ordinary browser use. Optional local HTTPS binds one private IPv4 or loopback address, default port 8444. Both listeners share one Uvicorn lifecycle, database and party lock. Health advertises the install URL only after startup.
- The service worker only handles failed host navigations. It stores no app data, queues no writes and leaves API and guest requests alone. API and health responses use no-store. HTML, worker and manifest revalidate. A changed Vite entry offers a manual reload on return or during extended use. Avoid automatically refreshing a bartender or editor session.

### Suggestion Engine ("What Can I Make?")
- Hierarchy-aware inventory matching with ancestor traversal
- Discover lists suggestions up to two ingredients short. The exact filters exclude substitutions and skipped requirements. All matches shows these with a review note. The host recipe list requests strict matching for Can Make. Existing API consumers retain the default tolerance rules.
- The combined host layout uses desktop navigation and a phone bottom bar. Discover shows the live queue beside the index on desktop and a compact queue link above it on phones. The party shortcut opens the planner when closed and Orders when active.
- Almost ready and Discover shopping share a one-serving check. Count distinct missing ingredients including rare requirements. Exclude drinks with additional unresolved swaps or checks. Rank purchases by number of recipes and allow saving a suggestion.
- Surprise me stays within the current Discover results. Stocked drinks rank first, with preference for starred recipes, shared flavor tags and less frequently served recipes. The feature highlights a ready unstarred drink with flavors from favorites, then an eligible daily pick, then the highest-ranked match. Drinks requiring review or missing ingredients are labeled.
- Explicit shopping picks persist across devices in Home Bar. They stay separate from automatically suggested purchases. Checking one off does not change stock.
- Batch scaling: +/- servings with scaled amounts
- The daily pick remains stable per calendar day in `app_settings`. Guest menus show only the party selection.

### Party planning

- Open **Host a party** or enter an optional count in HomeHub Household → Home bar → Plan a party. The dashboard shows the link when the Home Bar status advertises `party_planning`. Only the count travels in the URL fragment. An existing draft keeps its own count until the host chooses the imported value. HomeHub owns events, reminders and room controls. No calendar sync is required.
- Settings, Discover and the header open the same planner. New parties include every ready cocktail and mocktail. Refresh checks availability without changing selections. Select all ready adds ready drinks to the existing choices. Deselect all clears selections. Unavailable recipes are collapsed by default.
- Home Bar stores one versioned plan in `app_settings`. Save for later persists it across devices without opening orders. New party resets the editor only. Start party refreshes stock and asks for confirmation before saving pending edits and opening orders.
- Default to eight guests and shopping for one of each selected drink. Estimate supplies enables a guest target (initially two drinks each). Preserve older plans with estimation enabled. Support 1–500 guests, 1–20 drinks per guest and up to 1,000 recipes. Split remaining estimates after fixed quantities, with at least one serving per automatic selection. Show differences from target. Estimates never cap orders.
- Link each shopping item to the drinks using it. Round shortages up to whole suggested packages using a matching active bottle size first, then category estimates such as 750 ml for spirits or vermouth. Show measured shortages separately. Unknown sizes use the required minimum. Package sizes never affect stock deductions.
- Each preview calculates the entire menu against one set of bottle balances using the same matching rules as service. Sum measured needs and shortages by ingredient before rounding displayed ml up. Show optional lines, garnishes, unknown units and incomplete recipes separately. Check fresh ingredients manually. Refresh stock after changing inventory. Saving a plan neither reserves nor deducts stock.
- Save individual ingredients to Discover’s shopping list. Quantities remain on the plan and update with inventory. Checking off an ingredient does not refill a bottle.
- Host routes are `GET` and `PUT /api/party/plan`, `POST /api/party/plan/preview` and `POST /api/party/plan/start?version=…`. A stale version cannot save or start. Starting requires a saved menu and a closed bar. Start the menu before selecting Social to keep it curated. While live the planner links to orders, Settings and available HomeHub controls.

### Guest Ordering (Party Mode)
- HomeHub Social alone defaults to a snapshot of drinks that pass the strict Can Make test at activation. This includes mocktails and requires enough stock for one serving of each drink considered independently. Optional ingredients and garnishes are excluded. Required manual quantities go to Check first. Stock is neither reserved nor continuously rechecked.
- The host options endpoint groups drinks into Ready, With swaps, Check first and Missing and marks one-ingredient gaps for Almost ready and gives reasons per ingredient. Only Ready counts in the HomeHub summary and automatic party menu. Custom selection and saved plans can include other drinks. An empty selection, no eligible drinks on automatic start, or missing custom IDs leaves the bar closed. Both guest views and order creation honor the same selection. Existing sessions keep their original menu, including legacy unrestricted sessions.
- While open, /plan shows elapsed time, counts by ticket stage, a menu preview, closing actions and Household shortcuts. Guests ordering counts distinct names on noncancelled orders, separate from HomeHub guest connections. GET /api/party/room projects only room mode, light count and playback details for the active session. Missing HomeHub data never blocks orders.
- Guest pages check for Last Call and closure even while tracking a ticket. Last Call uses the observed playback volume as its starting point and stops changing audio on mute or a manual level change.

- End Party shows a confirmation with the latest open ticket count. Confirmation closes all unfinished tickets. The host screen passes the displayed session ID for End Party and Last Call. The server rejects a different session under the lifecycle lock. Older callers without an ID retain their previous behavior.
- Settings shows the saved tip handle even while closed. Closed menus and the HomeHub invitation projection omit its value.
- Invite guests on the live dashboard and in Settings opens Household with an explicit Wi-Fi request. HomeHub handles the QR codes and invitation lifecycle. Only the referring origin is sent. A browser that suppresses the referrer falls back to the manual Show QR flow. A reload must not create another invite.
- Use HomeHub’s invitation and `/guest/bar` on isolated Wi-Fi. Music & lights stays in HomeHub. Returning to Bar restores the tab’s ticket through the gateway. The light menu uses local icons without fetching host photos.
- The standalone `/menu` is for trusted devices only. It shows recipe photos or illustrations and reads the party name, Last Call, optional tip handle and drink list together. A numeric ticket in tab storage restores progress for that party. Ticket numbers alone do not provide access control. Never expose the host app to guest Wi-Fi.
- Both menus support search by drink, category or glass, a mocktail filter, name and optional request. Orders require an active session and a drink on its menu. Guests follow Sent → Making → Ready → Served and can order again after delivery or cancellation.
- Order queue: Pending → Making → Ready → Delivered with state machine
- Guest status polls every five seconds. The host queue and Bartender poll every 2.5 seconds.
- On delivery with stock deduction enabled, claim the order transition once and apply one serving in the same transaction. Reserve lines with fewer bottle choices first. Prefer exact matches, then descendants or equivalent juices, using lower bottle IDs first within each group. Split a pour across bottles if needed. Recipe details and Bartender show the matched bottles. A shortage uses up the available amount without taking stock below zero.
- Use measurable recipe volumes for automatic deduction. Optional ingredients, garnishes, unmeasured substitutions and units without a defined volume require manual adjustment if used. Batch previews calculate shortages without changing inventory.
- Party analytics: drinks served, unique guests, most popular, peak hour
- Party history with past session stats
- QR code and copyable link based on the current origin. Guests need network access.
- Venmo tip jar on guest menu

### Bartender Mode
- Desktop Orders groups waiting, making and ready tickets in columns. Phones put ready drinks first. Open a ticket from Orders or Discover to focus it in `/bartender?ticket=<id>`. Use the ticket picker or queue to switch. New arrivals do not replace the selected order.
- Bartender shows guest requests, bottle matches, one-serving quantities in the recipe's units and ordered steps. When the current ticket leaves the queue, select the oldest making order, then ready, then waiting.
- Start making → Mark ready → Serve. Only Serve completes delivery and requests stock deduction. Cancellation requires confirmation. After a connection failure, changes wait for a fresh queue.
- While making a drink, start, pause, resume or reset a step timer. Shake, stir, blend and muddle default to 15, 30, 20 and 10 seconds. Explicit seconds or minutes take precedence. Ranges use the upper bound.
- Checked steps and timer deadlines stay in the host tab's session storage across reloads and ticket switches. They do not sync across devices. Orders and Bartender show completion alerts and attempt a chime if the browser allows it. Leaving these views or suspending the browser can delay alerts. Completing a timer checks the step without advancing the order.

### HomeHub integration

- HomeHub reads `GET /api/status` and caches the summary for ten minutes. The host widget and guest page use `cocktail_suggestion` and `suggested` respectively. Both fields refer to the same pick. A failed calculation reports an unknown count.
- A bodyless `POST /api/party/activate` uses the stock-based menu without echoing Social mode or replacing the music. Starting a custom menu also leaves the room and playback alone. Starting twice reuses the same session. The host ends the party.
- Home Bar uses optional server-only settings `HOME_HUB_URL` and `HOME_HUB_API_KEY` for protected controls. Keep these controls off unless the connection is approved. A configured connection does not guarantee device availability. No owner key belongs in the browser.
- Drink preparation can request Hue color. Last Call waits 15 minutes with or without device controls. Manual end cancels the timer. Restarting the service during a fade leaves the party open and clears the banner.
- HomeHub opens ordering only for an accepted host Social request. Its guest gateway reads the uncached GET /api/party/guest-menu, submits a session-bound POST /api/orders and looks up GET /api/orders/{id}/progress only for tickets from that invitation. The ticket projection excludes guest names and notes. These LAN endpoints must stay behind the gateway for isolated guests.
- Host controls and Sonos favorites stay in HomeHub. Switching lighting scenes or playing music never reopens a closed bar. Ending the party leaves the room and guest access under separate host control.
- The dashboard may open the bar in a frame or another tab. A LAN menu link does not grant access through the separate HomeHub guest gateway.

## Database Schema (8 tables)

| Table | Purpose |
|-------|---------|
| `ingredients` | Hierarchical tree (self-referential parent_id) |
| `bottles` | Physical inventory with tracking units, quantities and liquid levels |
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
- `GET /api/recipes/{id}/availability?servings=1` — Per-line stock, bottle matches and volume shortfalls for 1–50 servings
- `GET /api/recipes/{id}/similar` — Similar cocktails

### Suggestions
- `GET /api/suggestions` — Recipes ranked by availability
- `GET /api/suggestions/random` — Random makeable cocktail
- `GET /api/suggestions/shopping-list` — Shopping maximizer
- `GET /api/preferences/shopping` and `PUT /api/preferences/shopping/{ingredient_id}?saved=true|false` — Host shopping picks
- `GET /api/suggestions/cocktail-of-the-day` — Featured daily pick (stable per day)

### Party Mode
- `GET /api/party` — Party state + session info
- `POST /api/party/activate` — Start party
- `POST /api/party/deactivate` — End party
- `POST /api/party/last-call` — 15-minute wind-down
- `GET /api/party/options` — All recipe names, IDs and categories for the host
- `GET /api/party/menu` — Trusted menu with party details and recipes, excluding host order counts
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
| Party planner | `/plan` | Shared draft, menu, servings and shopping |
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
