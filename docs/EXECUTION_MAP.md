# Execution map

Use the [spec](PROJECT_SPEC.md) for behavior and the [journal](DEVELOPMENT_JOURNAL.md) for evidence. These recommendations do not authorize deployment or device changes.

## Released design and review order

The owner selected the [combined design](design/combined.html). The [design roadmap](DESIGN_ROADMAP.md) describes each phase and its acceptance checks.

1. Review the desktop and phone implementation of Discover, recipe browsing and hosting navigation.
2. Review the My Bar editor, restock flow and measured ingredient availability.
3. Review the flavor search, favorite-based recommendations, photo gallery and saved shopping list on both layouts.
4. Review the queue and Bartender on a phone and desktop. Verify handoffs and timer audibility in the room after release.
5. Review both guest menus. Verify ticket privacy with two physical phones and a fresh HomeHub invitation.
6. Review the saved party plan across devices. Verify measured shortages against actual bottles and check the curated menu after starting Social. The Household planner link appears once HomeHub refreshes the updated bar status.

## Checks for the current release

Server verification passed. Initial owner review covered navigation, My Bar, Recipes and Discover. First recheck the phone editor with browser controls and keyboard visible. Track any remaining scrolling or tap delays by screen. Then test planning across two devices, the queue and timers, and the hosting checks below. Finish with a full rehearsal.

The household staples release passed server checks. Next verify the additive database update and one-time import repairs on the owner-run release. Check sugar without an amount, bananas by count, Gold Rush, required mint, Whiskey Sour swaps and agreement between Almost ready and Discover shopping. Check that Settings and Social start from available drinks, that custom menus survive Social, and that empty stock never opens the full catalogue. Confirm stable servings controls, editor scroll boundaries, keyboard navigation and Tip Jar feedback on a real phone.

The next planned feature is [standalone PWA installation](DESIGN_ROADMAP.md#next-steps) on phone and desktop. Keep the ordinary browser experience usable throughout.

| Order | Next work | Done when |
| --- | --- | --- |
| 1 | Verify the released phone workflow with [HomeHub hosting #140](https://github.com/agatte/home-hub/issues/140) | A phone on isolated guest Wi-Fi can view only the curated menu, order and track its drink through the approved gateway. Host controls stay private. |
| 2 | Verify owner controls in HomeHub | A controlled trial verifies Sonos, lighting and Social mode through the signed-in dashboard. A denied request leaves ordering usable and gives clear feedback. |
| 3 | Test bartender usability at a real party | Record where hosts pause or lose track of orders before deciding on gestures, shortcuts or automatic starts. |

## Maintenance

Use a small GitHub issue for work with a decision or dependency. Link it here when selected. List the expected user outcome and verification. Move completed results to the journal, and keep speculative ideas in [Future Development](FUTURE_DEVELOPMENT.md).
