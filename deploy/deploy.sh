#!/usr/bin/env bash
# Home Bar — Re-deploy after pulling updates
# Usage: cd /home/anthony/home-bar && git pull && bash deploy/deploy.sh
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "=== Home Bar Deploy ==="

# --- Update Python deps ---
echo "--- Updating Python dependencies ---"
"$PROJECT_DIR/venv/bin/pip" install -r "$PROJECT_DIR/requirements.txt" -q
echo "Done"

# --- Rebuild frontend ---
echo ""
echo "--- Rebuilding frontend ---"
cd "$PROJECT_DIR/frontend"
npm install --silent
npm run build
echo "Done"

# --- Restart service ---
# daemon-reload picks up any changes to deploy/home-bar.service.
# Both commands are in /etc/sudoers.d/home-bar so no password prompt.
echo ""
echo "--- Restarting service ---"
sudo /usr/bin/systemctl daemon-reload
sudo /usr/bin/systemctl restart home-bar
echo "Service restarted"

# --- Health check ---
echo ""
echo "--- Verifying deployment ---"
sleep 3

if curl -sf http://localhost:8001/health > /dev/null 2>&1; then
    echo "Health check: PASSED"
    curl -s http://localhost:8001/health | python3 -m json.tool
else
    echo "Health check: FAILED"
    echo "Check logs: journalctl -u home-bar -n 30 --no-pager"
    exit 1
fi

echo ""
echo "=== Deploy complete ==="
echo "Status: systemctl status home-bar"
echo "Logs:   journalctl -u home-bar -f"
