# Future Development Ideas

These are proposals. The [execution map](EXECUTION_MAP.md) tracks priorities, including event planning with HomeHub.

---

## Room sound follow-up

The dashboard and bounded Household mic check are in local testing. Compare device placement and speaker spill before considering continuous adjustment. The one-shot check measures overall sound and cannot distinguish music from conversation.

## Large Changes

### 1. Bar Economics Dashboard
Track the real cost of running your bar. Cost-per-drink calculations based on bottle prices and recipe amounts, monthly/quarterly spend trends, most and least expensive cocktails you make, "cost to restock" estimates, and price-per-serving breakdowns. Includes charts showing spending over time and which spirit categories eat the most budget. Actually useful when you're deciding whether to restock that $60 bottle of mezcal or grab the $30 one.

### 2. Flavor Profile System + Natural Language Search
Tag every recipe and ingredient with flavor dimensions (sweet, sour, bitter, boozy, fruity, smoky, herbal, spicy). Then let users search by vibe instead of name: "something refreshing with gin" or "strong and bitter" or "sweet but not too sweet." The suggestion engine already does availability matching — this adds *taste* matching on top of it. Could auto-infer profiles from ingredient composition (citrus juice = sour, simple syrup = sweet) and let users refine.

### 3. Printable Cocktail Menu Generator
Design and export a real cocktail menu as a styled PDF. Pick recipes, choose a layout template (single-page, booklet, tent card), customize the header/bar name, and generate a print-ready menu. Useful for actual parties — print it, fold it, put it on the bar. Could also generate a shareable image version for texting to guests before they arrive. The current QR code gets guests to the digital menu, but a physical printed menu on the bar adds a completely different feel.

### 4. Seasonal & Weather-Aware Suggestions
Pull local weather data and adjust the suggestion engine accordingly. Cold and rainy? Push hot toddies, Irish coffees, warm cocktails to the top. 95 degrees outside? Frozen margaritas, spritzes, and anything on ice. Tag recipes with season/weather affinity and let the engine factor it in alongside inventory availability. Pairs naturally with the existing "Surprise Me" button — make it context-aware instead of purely random.

---

## Medium & Small Ideas

### 5. Perishable Ingredient Tracking
Vermouth goes bad in 4-6 weeks after opening. Cream liqueurs expire. Fresh citrus juice is a 1-day ingredient. Track "opened on" dates, flag bottles that are likely past their prime, and surface warnings on recipes that use degraded ingredients. Simple date field + a lookup table of shelf-life-after-opening per ingredient category.

### 6. Drink History & Personal Journal
Log every drink you actually make (not just party orders) with a timestamp, optional rating, and notes. Build a "most made" leaderboard, see your drinking patterns over time, and track which new recipes you've tried vs. your go-to rotation. Different from party analytics — this is your personal bartending journal.

### 7. Guest Profiles & Preferences
When a guest places an order, remember them. Track returning guests' favorites, allergies (no nuts, no dairy), spirit preferences, and past orders. Next time they visit, the guest menu could show "Your usual?" at the top. Stores by guest name with fuzzy matching so "Mike" and "Michael" link up.

### 8. Garnish & Supplies Tracking
Track non-liquid bar supplies: cocktail picks, napkins, straws, ice molds, citrus fruits for garnish, mint, olives, cherries. Simple checklist-style inventory so you don't realize you're out of limes halfway through a party. Could flag recipes where you have the liquid ingredients but are missing the garnish.

### 9. Multi-Location Bottles
Support bottles being in different spots — main bar, kitchen, outdoor bar cart, storage closet. Filter suggestions by location so you're not running to the basement mid-party. Simple location tag per bottle, location filter on the inventory and suggestion pages.

### 10. Recipe Video & Technique Library
Link recipes to technique tutorials — what does "dry shake" mean, how do you properly muddle, what's a rinse vs. a float. Either embedded YouTube links or short written guides. Useful for guests who want to learn, or for you when you're trying a technique you haven't done before.

### 11. Bartender Mode — Phase C (gestures + auto-advance)
Swipe-right on the main action button to advance; swipe-left on an Up Next card to jump to that order. "Auto-advance" toggle in the top strip: completing a delivery auto-starts the next pending order. Sound cue on new order arriving. Keyboard shortcuts (Space = advance, Esc = exit). Deferred pending live party testing of Phase A+B.

---

## Shipped

- **Cocktail of the Day** — auto-featured daily pick weighted toward less-made recipes; shown on Discover and Guest Menu. Shipped 2026-04-19.
- **Tasting Notes on Bottles** — per-bottle notes field with inline edit on bottle cards and entry during add flow. Shipped 2026-04-19.
- **Bartender Mode Phase A** — chrome-less `/bartender` focus view with auto-advancing queue, step/ingredient/action layout, color tinting. Shipped 2026-04-19 (`f198c1a`).
- **Bartender Mode Phase B** — inline shake/stir/blend/muddle timers with circular progress ring, two-tone audio cue on completion, auto-check step. Shipped 2026-04-19 (`84f6850`).

---

*The original brainstorm dates from April 2026. See the [journal](DEVELOPMENT_JOURNAL.md) for subsequent work.*
