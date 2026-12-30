# Execution map

Use the [spec](PROJECT_SPEC.md) for behavior and the [journal](DEVELOPMENT_JOURNAL.md) for evidence. These recommendations do not authorize deployment or device changes.

## Design review and build order

The owner selected the [combined design](design/combined.html). The [design roadmap](DESIGN_ROADMAP.md) describes each phase and its acceptance checks.

1. Review the local desktop and phone implementation of Discover, recipe browsing and hosting navigation.
2. Review the local My Bar editor, restock flow and measured ingredient availability before release.
3. Review the local flavor search, favorite-based recommendations, photo gallery and saved shopping list on both layouts.
4. Review the local queue and Bartender on a phone and desktop. Verify handoffs and timer audibility in the room after release.
5. Review both local guest menus. After a coordinated release, verify ticket privacy with two physical phones and a fresh HomeHub invitation.
6. Review the saved party plan across devices. Verify measured shortages against actual bottles and check the curated menu after starting Social. The Household planner link appears once HomeHub refreshes the updated bar status.

## Checks for the current release

The six design phases have been reviewed locally. Follow the [coordinated release checklist](RELEASE.md) before the remaining physical checks.

| Order | Next work | Done when |
| --- | --- | --- |
| 1 | Verify the released phone workflow with [HomeHub hosting #140](https://github.com/agatte/home-hub/issues/140) | A phone on isolated guest Wi-Fi can view only the curated menu, order and track its drink through the approved gateway. Host controls stay private. |
| 2 | Verify owner controls in HomeHub | A controlled trial verifies Sonos, lighting and Social mode through the signed-in dashboard. A denied request leaves ordering usable and gives clear feedback. |
| 3 | Test bartender usability at a real party | Record where hosts pause or lose track of orders before deciding on gestures, shortcuts or automatic starts. |

## Maintenance

Use a small GitHub issue for work with a decision or dependency. Link it here when selected. List the expected user outcome and verification. Move completed results to the journal, and keep speculative ideas in [Future Development](FUTURE_DEVELOPMENT.md).
