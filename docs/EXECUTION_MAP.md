# Execution map

Use the [spec](PROJECT_SPEC.md) for behavior and the [journal](DEVELOPMENT_JOURNAL.md) for evidence. The following priorities are recommendations. They do not authorize deployment or device changes.

| Priority | Next work | Done when |
| --- | --- | --- |
| 1 | Coordinate guest access with [HomeHub hosting #140](https://github.com/agatte/home-hub/issues/140) | A phone on isolated guest Wi-Fi can view only the curated menu, order and track its drink through the approved gateway. Host controls stay private. |
| 2 | Establish limited HomeHub authorization for device controls | The owner approves the scope. A controlled trial verifies playlist, volume, lighting and Social mode. A denied request leaves ordering usable and gives clear feedback. |
| 3 | Improve recipe and stock accuracy | Show rare and ignored omissions clearly. Distinguish multiple bottles of the same ingredient. Verify deduction against the bottle actually used. |
| 4 | Plan drinks for an event with HomeHub | An event produces an editable shortlist including alcohol-free choices, shared ingredients and a shopping list. HomeHub owns reminders. |
| 5 | Test bartender usability at a real party | Record where hosts pause or lose track of orders before deciding on gestures, shortcuts or automatic starts. |

## Maintenance

Use a small GitHub issue for work with a decision or dependency. Link it here when selected. List the expected user outcome and verification. Move completed results to the journal, and keep speculative ideas in [Future Development](FUTURE_DEVELOPMENT.md).
