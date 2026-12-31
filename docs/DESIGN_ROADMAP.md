# Home Bar design and UX roadmap

**December 30, 2026 · Combined host design selected.** The first implementation covers responsive navigation, Discover, recipe browsing and the queue summary. The [original comparison](design/preview.html) and [combined prototype](design/combined.html) remain offline references with sample data.

## Combined host preview

Open [the combined design](design/combined.html) and switch between Desktop and Mobile. Discover pairs the After Hours feature with a searchable Field Notes index and the Counter queue. On a phone, the queue becomes a shortcut above the index. Try searching for gin, switching to Bartender to mark a drink ready, then returning to Recipes. Your search and ticket progress carry over between layouts. Reload to reset the sample data.

This is a design study for the host. Guest ordering and HomeHub controls remain outside this preview.

## What to try

| Concept | Quick test | Best fit | Tradeoff |
| --- | --- | --- | --- |
| 01 · After Hours | Choose Surprise me, open a drink and check the ingredients. | Discover when you have no drink in mind. Warm plum, gold and illustrated glassware give the bar a recognizable style. | A large featured drink leaves less space to compare recipes. |
| 02 · Field Notes | Search for gin, select One short, then open Clover Club. Check which ingredient is missing. | Recipes when you have a bottle or ingredient in mind. Botanical artwork and compact rows make the catalog easy to scan. | A long index needs clear filtering and a reliable way back to your place. |
| 03 · Counter | Mark the Negroni ready. Serve a ready ticket, then finish the queue. | Bartender during a party. The current recipe, amounts and next action share one screen. | An order queue is a poor starting point when the bar is closed. |

The studies deliberately explore different tasks. They are not three complete themes for every screen. Search, availability, ticket changes and the rotating pick are simulated. The recipes are examples. The real app remains the reference for inventory, order states and permissions.

## Selected direction

Use **After Hours** for the overall identity. Give the featured drink enough room for recognizable glassware, a short flavor description and a clear way to open the recipe. In the current phone view, a large generic image can push useful details below the fold. Reserve large artwork for the featured drink and use small illustrations when a recipe has no photo.

Borrow **Field Notes** search and list layout for browsing. Use **Counter** measurements, queue counts and large actions in Bartender. Keep the same warm gold, spacing, icon meanings and controls across the host app. Use serif type for drink names and plain, high-contrast numbers for measurements, timers and quantities. Keep the guest menu light and readable.

## Recommended build order

Each phase ends with a usable workflow. Review one phase before moving to the next.

1. **Design and navigation · released.** Review the route from Discover to a recipe and back on phone and desktop. Check the bottom navigation, search, list position, illustrated fallback and active order counts. My Bar and Settings stay accessible alongside the three prototype screens. Host a party opens the planner. While the bar is open the status link returns to hosting. Bartender keeps its focused workspace and timers. HomeHub controls invitations, lighting, Social and music.
2. **Inventory and availability · released.** Review My Bar on desktop and mobile. Add two bottles for the same ingredient, change their low-stock alerts and refill one. Compare a single serving with a larger batch and check the bottle names, shortage and optional swaps. Fresh and garnish filters support a manual check. See the [stock rules](PROJECT_SPEC.md#inventory-management) before the first deployment.
3. **Recipes and discovery · released.** Star a favorite, look for another ready drink with similar flavors and try Surprise me with Zero proof selected. Switch between compact rows and Gallery. Open a recipe, adjust servings and save a missing ingredient. Check it off under Discover → Shopping list. See [the spec](PROJECT_SPEC.md#cocktail-recipes) for photo coverage and recommendation rules.
4. **Bartender workflow · released.** Open a ticket, start a timer, switch orders and return. Check ready drinks before serving, then verify stock. A simulated gathering covered multiple orders and interruptions. Observe the phone controls and audible alerts during a small gathering before further changes.
5. **Guest experience · released.** Use HomeHub’s guest invitation on an isolated phone. Search for a drink, filter mocktails, add a request and return from Music & lights to the same ticket. Confirm a second phone cannot see the first ticket, then check expired access, Last Call and closure. Test the direct menu separately on a trusted device. Physical phone and room checks remain open.
6. **Party planning with HomeHub · released.** Enter a guest count in Household or open Host a party. Add drinks including mocktails, check shared stock, adjust servings and save. Reopen on a second device. Start this menu in Home Bar before choosing Social in Household. Verify the guest menu stays intact. Event scheduling and reminders remain with HomeHub.

## Next steps

7. **Phone scrolling and touch response · implemented locally, phone verification pending.** Open an item, edit Notes, rotate the phone, scroll with the keyboard open and reveal the browser controls. Check that Remove stays accessible, Keep item restores the draft and only the editor scrolls. On Discover and Recipes, open a drink far down the list, return to the same position and tap the active tab to return to the top. Try rapid search and the last row with browser controls visible. Record the screen, action and browser if lag persists.
8. **Install Home Bar as a Progressive Web App (PWA) · implemented locally, device verification pending.** Let the owner install the standalone host app on phone and desktop, launch Discover from its own icon and use it without opening HomeHub. Plan a trusted local HTTPS address, manifest, icons, standalone layout and update behavior. Keep the host private and the guest gateway separate. Test install, relaunch, safe areas and upgrades on both devices. Show a clear disconnected state and avoid caching private responses or replaying orders or stock changes offline.

## Already released and still to verify

The six-phase redesign passed server verification. Initial owner testing covered design and navigation, My Bar, Recipes and Discover. Party planning, queue and Bartender, guest access, room controls and the full party rehearsal still need real-world checks. See the [execution map](EXECUTION_MAP.md).

Keep unselected ideas in [Future development](FUTURE_DEVELOPMENT.md). Record approved behavior in the [spec](PROJECT_SPEC.md) and completed outcomes in the [journal](DEVELOPMENT_JOURNAL.md).


## Desktop and phone review · December 31

| Area | Finding and change |
| --- | --- |
| Discover and Recipes | Preserved search, filters and list position on return. Unified small section headings across recipe details and Settings. |
| My Bar | Corrected singular counts and replaced the empty low-stock action with a status. Checked the editor in portrait and landscape. |
| Planning and hosting | Prevented failed status checks from opening a misleading draft. Made the mobile invitation action a full row and removed it when status is stale. |
| Invitations | The old link landed partway down Household. A direct Home Bar visit now opens the Wi-Fi panel and requests a single guest invitation. The Wi-Fi code can appear while the app code loads. |
| Settings | Separated HomeHub invitations from the direct menu for trusted devices. The latter is collapsed by default. |
| Bartender and queue | Added a return to hosting at phone widths and a direct route from an empty queue to party management. |
| Trusted guest menu | Last Call points guests with an open order to pickup. A first visit before opening no longer implies an order was cancelled. |
| Keyboard navigation | Added a skip link, focus return after QR dismissal and tab navigation within the dialog. Unknown host routes return to Discover. |

Checked with isolated records and simulated services. The installed phone app, real QR scans and a multi-guest event remain physical checks. See the [execution map](EXECUTION_MAP.md) for next steps.
