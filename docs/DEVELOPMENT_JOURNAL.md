# Development journal

## 2026-12-31 · Desktop and phone usability audit

- Owner testing confirmed basic counts and guest notices through closure. The invitation shortcut landed above the Wi-Fi controls as Household loaded.
- Updated dashboard and Settings invitations, separated trusted menu sharing, restored the phone return path from Bartender, and clarified stock, recipe, planner and guest states. Checked synthetic screens from 320 to 1366 pixels. The invitation dialog requires the companion HomeHub update.
- Release and device verification remain separate. No real invitations were created during the audit.

## 2026-12-31 · Hosting dashboard and guest notices

- Owner rehearsal confirmed Social lighting, invitation, guest ordering, ticket updates and cancellation. Some favorites failed to queue and another started silently.
- Built the live dashboard, guest notices and volume-aware fade locally. Checked the isolated order lifecycle with HomeHub disabled and exercised the dashboard at 320, 390 and 1280 pixels with synthetic data. Physical playback, microphone and invitation checks remain for a coordinated release.

## 2026-12-31 · One hosting flow

- Unified the closed-bar shortcuts at Host a party. New menus include ready drinks automatically. Reopening a saved menu keeps additions, exclusions and estimates. Refresh checks inventory without changing the selection.
- Added optional guest estimates, recipe names on shopping items, suggested whole packages and a review before opening orders. Exact shortages and deductions use existing inventory math. The start confirmation saves the current plan before opening. HomeHub Social remains separate.
- Verified 235 backend tests including offline planned service through delivery and closing, four timer tests, lint, build and synthetic Edge flows at phone and desktop widths. Updated browser coverage for the shared planner, saved estimates and pre-opening review.
- Local changes only. After release, repeat the rehearsal with actual inventory, two devices and a fresh HomeHub guest invitation.

## 2026-12-31 · Installable Home Bar

- Owner confirmed sugar, bananas and Party Mode on the previous release. Added a standalone app identity, local icons, installation help and a Discover launch page. Replaced remote font loading with the local fallback stack.
- Optional private HTTPS shares the existing server lifecycle with HTTP. HomeHub’s status and order integration remains on its original endpoint. The guest menu has no host install prompt. Failed navigation shows a reconnect page. The worker has no cache or write queue.
- Local checks passed with 233 Python tests, four Node tests, lint, production build, synthetic HomeHub hosting, loopback HTTP and HTTPS, and Edge installability at 390 and 1366 pixels. Tested simulated install events, offline recovery, update notices and guest separation. Mobile regression checks included 320-pixel and landscape layouts.
- Pending release, trusted-network verification and actual installation on owner devices. See the [installation instructions](../README.md#install-home-bar-on-a-phone-or-desktop).

## 2026-12-30 · Solid ingredients and one-ingredient gaps

- My Bar suggests tracking units and keeps earlier liquid measurements intact. Count and gram balances follow preparation and delivery. On hand entries need no amount.
- Added measured alternatives, manual flavor checks, six house recipes with duplicate protection, and targeted ingredient repairs for imported recipes. Almost ready and shopping recommendations use the same distinct gaps.
- Local verification passed with 225 Python tests, four Node tests, both linters, a production build, synthetic Edge checks from 320 to 1366 pixels and a simulated HomeHub guest order through delivery and close. Verified repeat migration, retained stock, recipe repairs and duplicate protection on isolated records. No production data changed.

## 2026-12-30 · Household staples and party readiness

- Corrected water labels on lemonade recipes, including older imports. Staples stay visible in prep and skip inventory deductions. Existing stock records stay intact.
- Added pantry choices, specific ingredient matches, measured syrup swaps, ingredient explanations and host menu groups. HomeHub’s ready count follows the same one-serving rule.
- Local checks passed with synthetic data. 221 Python tests, four Node tests, both linters, production build, Edge phone and desktop checks including keyboard pantry selection and custom swaps, and simulated HomeHub guest ordering through delivery and close. Live stock, real devices and deployment remain unverified for this change.

## 2026-12-30 · Phone feedback and inventory menus

- The recipe page collapsed its stock summary between requests. Keep space for the summary and retain the ingredient layout during checks. Planning keeps the previous preview dimmed and inactive while recalculating.
- The editor now scrolls only its fields and leaves the title and actions visible. Apple documents [edge bounce](https://developer.apple.com/documentation/uikit/uiscrollview/bounces). The editor follows the [Fluent dialog layout](https://fluent2.microsoft.design/components/web/react/core/dialog/usage) and requests no boundary bounce. Check actual touch behavior on the owner's phone.
- Search focus encloses the icon and input. Enter advances grouped fields, preserves multiline notes and saves the Tip Jar with feedback inside the card.
- Quick Start previously treated no selections as the full catalogue. It now previews one-serving matches. A simulated HomeHub guest flow preserved a custom menu through Social, checked private tickets and delivery, then reopened with just the stocked recipe. No live devices used.

## 2026-12-30 · Release verification and phone feedback

- Home Bar #2 and HomeHub #863 passed owner-run postflight. Initial hands-on review covered design and navigation, My Bar, Recipes and Discover. Hosting and planning remain untested by the owner.
- Phone browser controls obscured removal at the bottom of a long item form. The local revision moves Remove into the sticky header, isolates scrolling, reserves space below Save and opens a separate confirmation. PWA installation is planned after mobile usability work.
- Compact hosting and short-screen navigation leave more room for search. Rapid recipe searches share a short typing delay. Discover reuses unchanged drink rows. My Bar avoids rebuilding the ingredient tree for each keystroke. Run `python tests/browser/mobile_navigation.py` alongside the editor check to exercise nine synthetic routes at 320, 390, 740 and 844 pixels, list returns, active tabs and search.
- Local checks passed for lint, build, 214 Python tests and four Node tests. Run `python tests/browser/bottle_editor.py` after building with Playwright and Edge available. Synthetic checks at widths 320, 390, 740 and 1366 covered viewport shrinkage, cancel, draft retention, error and retry. Physical browser bars, keyboard behavior and broader scrolling still need verification after release.

## 2026-12-30 · Coordinated release review

Reviewed all six local design phases with synthetic data. End Party now confirms the open ticket count. Last Call and End Party reject actions from a previous session in the host UI. Settings preserves the tip handle between parties and gives larger touch targets. Moving to another recipe resets batch size. Failed ingredient preference and history reads no longer look like empty lists, and preference writes report failures.

Home Bar passed 214 backend tests, four Node tests, Ruff, frontend lint and production build. Checked layouts at 320, 390, 768, 1024 and 1340 pixels. Exercised stock edits, recipe browsing, favorite and batch changes, failed preference writes, shopping, two-device planning, cancellation, timers, serving and closure. The simulated HomeHub flow retained the curated menu through Social, guest ordering and delivery. Tested expired and separate invitations and returning from Music & lights. HomeHub changes are confined to two frontend components and their tests.

Rehearsed the [release checklist](RELEASE.md) against an isolated previous-version database. The backup passed integrity checks, two migrations retained existing records, and the read-only release check matched the built frontend and rejected an active party. No publication, live data, server restarts, physical phones or room controls were involved. Check both repositories' current release results before deployment.

## 2026-12-30 · Party planning

Implemented [Phase 6](DESIGN_ROADMAP.md) locally. HomeHub Household can hand off a guest count to Home Bar. Hosts share one saved plan, adjust the serving split, compare combined requirements against current stock and save shopping picks. Start the saved menu before selecting Social. Scheduling and event reminders remain outside this planner.

Ruff, 213 backend tests, four Node tests, frontend lint, both frontend builds and 33 focused HomeHub tests passed. Edge checked the planner at 320, 390, 768 and 1340 pixels and Household at 320, 390 and 1340. Synthetic checks covered fixed portions, stock gaps, shopping picks, retry, stale versions and standalone service through closure. The isolated gateway simulation preserved the saved menu through Social, guest ordering and delivery. No live inventory, guest network or device trial and no deployment.

## 2026-12-30 · Guest ordering

Implemented [Phase 5](DESIGN_ROADMAP.md) locally in Home Bar and the companion HomeHub guest screen. Both menus have light cards, drink search, mocktail filtering, requests and four ticket stages. The trusted menu now reads a single ticket instead of searching orders by name. Invited guests still use the existing gateway.

Ruff, 211 backend tests, four Node service tests, frontend lint, both frontend builds and 40 HomeHub guest tests passed. Edge checks used synthetic menus at 320, 390, 768 and 1340 pixels. With HomeHub disabled, two guests with the same name ordered separately through reload, preparation, delivery, Last Call, retry and closure. The isolated gateway simulation checked invitation ownership, revocation, Social and simulated lighting and music. No live deployment, physical guest Wi-Fi or room test.

## 2026-12-30 · Bartender and order queue

Implemented the [fourth design phase](DESIGN_ROADMAP.md) locally. The queue and Bartender share order actions, cancellation confirmation and recovery after a failed update. Bartender keeps each ticket's checks and timer deadlines in the current tab, preserves short recipe instructions and shows bottle matches. The queue puts ready tickets first on phones.

Ruff, 210 backend tests, four Node service tests, frontend lint and the production build passed. With HomeHub disabled, a synthetic six-ticket party in Edge covered 320, 390, 768 and 1340 pixel widths. Verified switching tickets, keyboard timer start, pause and reload, completion on the queue, failed reads and writes, retry, cancellation, serving and party closure. No live party, physical phone, speaker or HomeHub device checks. No deployment.

## 2026-12-30 · Recipes and Discover

Implemented [Phase 3](DESIGN_ROADMAP.md) locally. Added shared flavor search, favorites, stock-aware recommendations, a photo gallery and saved shopping picks. Four original AI-generated mocktail images accompany imported recipe photos and illustrated fallbacks.

Ruff, 210 tests, frontend lint and the production build passed. Isolated Edge checks at 320, 390, 768 and 1340 pixels covered favorite removal, related recommendations, filtered Surprise me, gallery navigation, failed photos, saving and checking off ingredients, paging and scroll restoration. Rechecked delivery and closure with HomeHub disabled. No deployment, real-device testing or production data access.

## 2026-12-30 · My Bar and ingredient availability

Implemented the second [design phase](DESIGN_ROADMAP.md). My Bar now shows each bottle separately, with a searchable ingredient picker, stock editor and restock shortcuts. Recipe checks, strict discovery filters and delivery use a shared volume calculation. Measured balances persist across pours. The additive database migration was tested twice on an isolated existing table.

Ruff, 207 tests, frontend lint and the production build passed. Headless Edge covered 320, 390, 768 and 1340 pixel widths with synthetic stock. Verified adding and refilling on desktop and mobile, keyboard editing, low-stock and pantry filters, empty and failed requests, batch shortfalls, recipe navigation and a party through delivery and closure with HomeHub disabled. No production migration, deployment or device access. Next review My Bar before Phase 3.

## 2026-12-30 · Combined host design, first implementation

Implemented the [selected design](DESIGN_ROADMAP.md) for host navigation, Discover, recipe browsing and queue visibility. Kept the existing bartender actions, timers and party controls. Search includes ingredient names. Strict availability filters separate direct matches from skipped or substituted ingredients. An isolated test caught a stocked standalone ingredient being excluded as a root category. Directly stocked leaves now count.

Ruff, 203 backend tests, frontend lint and the production build passed. Headless Edge at 320, 390, 768 and 1340 pixels covered search, empty results, keyboard recipe opening, list restoration including pagination, queue counts and the bartender view. An isolated party with HomeHub disabled covered order creation, preparation, delivery and closure. A simulated request failure exposed the retry control. No deployment or real device verification. Next review the host screens before expanding inventory and availability work.

## 2026-12-30 · Design review

Added [three standalone studies](design/preview.html) and a [proposed roadmap](DESIGN_ROADMAP.md). The studies use sample drinks and tickets. Browser checks covered five widths from 320 to 1,330 pixels, opening a recipe, ingredient search, availability filtering and a four-ticket service. No app code or deployment changed. The next decision is which design to carry into Discover and recipe details.

## 2026-12-29 · Guest hosting integration

Added a restricted menu projection and ticket progress for HomeHub. Curated drinks and order validation use the same party as the direct menu. The Settings shortcut directs hosts to HomeHub for Social, lighting, music and Wi-Fi invitations. No new owner credential is needed.

All 202 Python tests, lint and the production frontend build passed. The isolated browser run covered guest ordering, bartender preparation, delivery, Last Call and ending the party. Verify a real invited phone and the room after the coordinated owner-run release.

## 2026-12-29 · Hosting and usability audit

**Scope.** Reviewed the eight browser routes, inventory, matching, recipe filtering, guest ordering, party lifecycle, HomeHub integration, deployment and repository workflow. The LAN app and Railway portfolio site have separate source histories.

**Hosting.** Settings listed only the first page of recipes and then limited display to 50. A lightweight catalogue now provides every menu option. Guests see changes in party state and actionable order failures. Closed, stale and off-menu requests are rejected. Host screens use the current party queue, including ready drinks. Ending a session cancels unfinished drinks before final statistics. Delivery and stock changes share one transaction.

**HomeHub.** Social mode can start a party without a JSON body. A callback does not reissue the mode or playlist. Dashboard and guest cards share one recommendation. Last Call runs once per session, waits independently of device access and stops on manual end. A restart clears an interrupted fade without closing a new party.

**Design.** Improved text contrast, keyboard focus, responsive navigation, bartender layout, timer input, missing-photo illustrations and link copying on HTTP. Loading a different recipe discards stale responses. The menu URL follows the working browser address.

**Verification.** The baseline had 193 passing Python tests and 12 frontend lint errors. The revised suite has 201 passing tests. Frontend lint and production build passed. An isolated browser run exercised the menu picker, guest order, queue, bartender delivery, Last Call and manual end at 320, 390, 768 and 1280 pixels. The test blocked external photos and device calls.

**Limits.** A guest network separated from the LAN still needs an approved route. Device authorization and physical behavior, real-party usability and live third-party imports were outside the isolated tests. Follow up in the [execution map](EXECUTION_MAP.md).
