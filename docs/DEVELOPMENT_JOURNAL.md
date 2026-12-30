# Development journal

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
