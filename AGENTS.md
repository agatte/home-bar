# Working on Home Bar

Start with the [README](README.md), [execution map](docs/EXECUTION_MAP.md) and the relevant [spec](docs/PROJECT_SPEC.md) section. Check the current branch, working tree and recent journal entry. Preserve unrelated local work. Keep changes focused and reuse the current stack.

## Working agreement

- The repository is public. Keep device addresses, credentials, private chats, inventory, guest details, photos and production output outside tracked files and GitHub discussions.
- Keep workstation and live data separate. Test workflows against synthetic or isolated records. Do not delete user files, clean worktrees or rewrite history.
- HomeHub owns events, guest access, Social mode, lighting and audio. Home Bar owns stock, recipes, curated menus, orders and bartender timers. Check both sides of an API change, including behavior when HomeHub is absent. Never copy an owner credential into the client or use live devices in tests.
- Keep the host app dark with warm gold accents. Keep guest ordering light, readable and touch-friendly. Check phone and desktop widths, keyboard navigation, empty states and failures.
- Add regression coverage for behavior changes. Run the README checks. For a hosting change, also exercise start, guest order, preparation, delivery and end with HomeHub disabled.
- Keep decisions in the spec, priorities in the execution map, and dated outcomes in the journal. Proposals stay in Future Development until selected. Link related issues instead of copying discussions.
- Publish and deploy only within the user's authorization. Follow the release checklist in the README. Report what was tested, what is live and which integrations remain unverified.

## Navigation

- HTTP routes and validation live under `backend/api/`. Business logic lives in `backend/services/`.
- Frontend pages, shared hooks and components live under `frontend/src/`.
- `tests/api/` exercises HTTP contracts. `tests/unit/` exercises service logic. The workflow in `.github/workflows/check.yml` verifies both layers.
