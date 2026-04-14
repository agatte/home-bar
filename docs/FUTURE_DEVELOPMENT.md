# Future Development Ideas

Brainstormed feature ideas for the Home Bar application, organized by scope.

---

## Large Changes

### 1. Bartender Mode
A dedicated "behind the bar" UI optimized for when you're actually standing behind the bar making drinks. Think iPad propped up on the counter. Large touch-friendly buttons, step-by-step guided instructions with timers (shake 15s, stir 30s), quick one-tap stock deductions, and a "next order" queue that auto-advances. No navigation chrome — just the current drink, the steps, and the queue. This replaces the current workflow of bouncing between the recipe detail page and the order queue while your hands are wet.

### 2. Bar Economics Dashboard
Track the real cost of running your bar. Cost-per-drink calculations based on bottle prices and recipe amounts, monthly/quarterly spend trends, most and least expensive cocktails you make, "cost to restock" estimates, and price-per-serving breakdowns. Includes charts showing spending over time and which spirit categories eat the most budget. Actually useful when you're deciding whether to restock that $60 bottle of mezcal or grab the $30 one.

### 3. Flavor Profile System + Natural Language Search
Tag every recipe and ingredient with flavor dimensions (sweet, sour, bitter, boozy, fruity, smoky, herbal, spicy). Then let users search by vibe instead of name: "something refreshing with gin" or "strong and bitter" or "sweet but not too sweet." The suggestion engine already does availability matching — this adds *taste* matching on top of it. Could auto-infer profiles from ingredient composition (citrus juice = sour, simple syrup = sweet) and let users refine.

### 4. Printable Cocktail Menu Generator
Design and export a real cocktail menu as a styled PDF. Pick recipes, choose a layout template (single-page, booklet, tent card), customize the header/bar name, and generate a print-ready menu. Useful for actual parties — print it, fold it, put it on the bar. Could also generate a shareable image version for texting to guests before they arrive. The current QR code gets guests to the digital menu, but a physical printed menu on the bar adds a completely different feel.

### 5. Seasonal & Weather-Aware Suggestions
Pull local weather data and adjust the suggestion engine accordingly. Cold and rainy? Push hot toddies, Irish coffees, warm cocktails to the top. 95 degrees outside? Frozen margaritas, spritzes, and anything on ice. Tag recipes with season/weather affinity and let the engine factor it in alongside inventory availability. Pairs naturally with the existing "Surprise Me" button — make it context-aware instead of purely random.

---

## Medium & Small Ideas

### 6. Perishable Ingredient Tracking
Vermouth goes bad in 4-6 weeks after opening. Cream liqueurs expire. Fresh citrus juice is a 1-day ingredient. Track "opened on" dates, flag bottles that are likely past their prime, and surface warnings on recipes that use degraded ingredients. Simple date field + a lookup table of shelf-life-after-opening per ingredient category.

### 7. Drink History & Personal Journal
Log every drink you actually make (not just party orders) with a timestamp, optional rating, and notes. Build a "most made" leaderboard, see your drinking patterns over time, and track which new recipes you've tried vs. your go-to rotation. Different from party analytics — this is your personal bartending journal.

### 8. Guest Profiles & Preferences
When a guest places an order, remember them. Track returning guests' favorites, allergies (no nuts, no dairy), spirit preferences, and past orders. Next time they visit, the guest menu could show "Your usual?" at the top. Stores by guest name with fuzzy matching so "Mike" and "Michael" link up.

### 9. Cocktail of the Day
Auto-select a featured cocktail each day (or week) from your makeable recipes, weighted toward ones you haven't made recently. Display it prominently on the home screen and guest menu. Could tie into the Home Hub dashboard widget — "Tonight's featured cocktail: Negroni."

### 10. Garnish & Supplies Tracking
Track non-liquid bar supplies: cocktail picks, napkins, straws, ice molds, citrus fruits for garnish, mint, olives, cherries. Simple checklist-style inventory so you don't realize you're out of limes halfway through a party. Could flag recipes where you have the liquid ingredients but are missing the garnish.

### 11. Multi-Location Bottles
Support bottles being in different spots — main bar, kitchen, outdoor bar cart, storage closet. Filter suggestions by location so you're not running to the basement mid-party. Simple location tag per bottle, location filter on the inventory and suggestion pages.

### 12. Recipe Video & Technique Library
Link recipes to technique tutorials — what does "dry shake" mean, how do you properly muddle, what's a rinse vs. a float. Either embedded YouTube links or short written guides. Useful for guests who want to learn, or for you when you're trying a technique you haven't done before.

### 13. Tasting Notes on Bottles
Rate your bottles and add tasting notes. "This bourbon is sweeter than Maker's, good for Old Fashioneds." Over time, build a personal flavor reference that helps you decide which specific bottle to use when a recipe just says "bourbon." Pairs well with the flavor profile system (#3) but works standalone too.

---

*Last updated: April 2026*
