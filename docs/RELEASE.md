# Home Bar and HomeHub release checklist

The redesign spans two repositories. The second change affects HomeHub’s Household card and invited Bar page. Use the existing owner-run deployment process between gatherings. No new accounts, API keys, scheduled tasks or Railway changes are required.

## Before restarting anything

- Review and merge each change after the required checks. Record the **merged** main and master revisions. Stop if the remote tips move, either server checkout has changes, an update or travel hold is active, or the installed revisions include unreviewed changes.
- On the server, check that Home Bar is closed, no guests are using invitations and the services are healthy. Record both installed revisions and HomeHub’s last deployed revision. Do not open Social during deployment.
- Confirm the ordinary HomeHub backup is current. Make a private Home Bar SQLite checkpoint before first startup with the new code. The following runs from the existing Home Bar server checkout and stops on a missing database or a failed backup. Keep the destination on the server.

```bash
venv/bin/python - <<'PY'
import os
import sqlite3
import tempfile
from pathlib import Path
os.umask(0o077)
source = Path("data/home_bar.db").resolve(strict=True)
folder = Path.home() / ".local/state/home-bar/releases"
folder.mkdir(mode=0o700, parents=True, exist_ok=True)
dest = Path(tempfile.mkdtemp(dir=folder)) / "before.db"
with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as db, sqlite3.connect(dest) as copy:
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='bottles'").fetchone():
        raise SystemExit("STOP unexpected database")
    db.backup(copy)
    if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise SystemExit("STOP backup verification failed")
print("Verified private checkpoint", dest)
PY
```

## Order of operations

1. Follow the [Home Bar upgrade steps](../README.md#release-to-the-existing-linux-host) for the tested main revision. Startup adds the nullable `bottles.remaining_ml` column once. Existing bottles use their percentage until a measured pour. A plan uses the existing settings table.
2. Run `venv/bin/python deploy/verify.py` with the bar closed. A mismatch, timeout or nonzero exit means stop before proceeding. Check My Bar and Discover on the trusted network.
3. Use HomeHub’s supported `scripts/deploy.sh --expected-target` with the reviewed full master revision. Verify the reported deployed revision, dashboard health and guest gateway. Allow up to ten minutes for a healthy bar summary refresh. Keep invitation links and logs private.
4. On a phone and desktop, open Household → Home bar. Send a count into the planner, include a mocktail, check shared supplies, save and reopen. Verify the agreed menu before starting it. Select Social only after starting this menu. Confirm the menu stays curated and check the room.
5. Use two fresh invitations on isolated Wi-Fi. Check the guest can return from Music & lights to the same ticket and the second phone cannot read it. Confirm preparation, timer sound, pickup and closing behavior. Serving deducts stock, so use a real serving or cancel a test order. End Party cancels all unfinished tickets. End guest access and adjust Social separately.

## If a check fails

Keep ordering closed and note the failing step. Preserve the checkpoint and both deployed revisions. Follow HomeHub’s deployment result for rollback status. Home Bar can run independently. Prefer a checked forward fix. Avoid an older writer that can update bottle percentages without updating the measured balance. Do not overwrite the working database with the checkpoint, since newer orders, stock and plans may already exist.
