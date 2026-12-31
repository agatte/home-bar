# Execution map

Use the [spec](PROJECT_SPEC.md) for behavior and the [journal](DEVELOPMENT_JOURNAL.md) for evidence. These recommendations do not authorize deployment or device changes.

## Hosting verification

Owner testing confirmed basic dashboard counts, ticket progress, Last Call and closure. Music, automatic volume and room behavior stay with HomeHub.

1. Verify the new Invite guests shortcut from installed desktop and phone apps after both updates. Check both QR codes, dismissal, expiry and a second guest.
2. Exercise simultaneous guest orders and verify separate ticket progress. Compare measured stock before and after a real serving.
3. Improve guest drink descriptions and browsing for longer menus. Preserve the separation between the invited app and the trusted menu.

## Released design and review order

The owner selected the [combined design](design/combined.html). The [design roadmap](DESIGN_ROADMAP.md) describes each phase and its acceptance checks.

1. Review the desktop and phone implementation of Discover, recipe browsing and hosting navigation.
2. Review the My Bar editor, restock flow and measured ingredient availability.
3. Review the flavor search, favorite-based recommendations, photo gallery and saved shopping list on both layouts.
4. Review the queue and Bartender on a phone and desktop. Verify handoffs and timer audibility in the room after release.
5. Review both guest menus. Verify ticket privacy with two physical phones and a fresh HomeHub invitation.
6. Rehearse Host a party across devices. Check the automatic menu, add an unavailable drink, confirm suggested packages and save for later. Update stock, refresh the plan, review and open ordering before Social. Verify measured shortages against actual bottles and check the curated menu after starting Social. The Household planner link appears once HomeHub refreshes the updated bar status.

## Checks for the current release

Server verification passed. Initial owner review covered navigation, My Bar, Recipes and Discover. First recheck the phone editor with browser controls and keyboard visible. Track any remaining scrolling or tap delays by screen. Then test planning across two devices, the queue and timers, and the hosting checks below. Finish with a full rehearsal.

The owner verified sugar, bananas and party menu groups. Keep the end-to-end guest and room checks below for a physical rehearsal.

[Standalone PWA installation](DESIGN_ROADMAP.md#next-steps) is ready for a private HTTPS deployment. Verify the certificate and trusted-network restrictions before activation. Check installation, relaunch, safe areas, connectivity recovery, a release update and the HomeHub link on real devices. Keep the HTTP integration working.

| Order | Next work | Done when |
| --- | --- | --- |
| 1 | Verify the released phone workflow with [HomeHub hosting #140](https://github.com/agatte/home-hub/issues/140) | A phone on isolated guest Wi-Fi can view only the curated menu, order and track its drink through the approved gateway. Host controls stay private. |
| 2 | Verify owner controls in HomeHub | A controlled trial verifies Sonos, lighting and Social mode through the signed-in dashboard. A denied request leaves ordering usable and gives clear feedback. |
| 3 | Test bartender usability at a real party | Record where hosts pause or lose track of orders before deciding on gestures, shortcuts or automatic starts. |

## Maintenance

Use a small GitHub issue for work with a decision or dependency. Link it here when selected. List the expected user outcome and verification. Move completed results to the journal, and keep speculative ideas in [Future Development](FUTURE_DEVELOPMENT.md).
