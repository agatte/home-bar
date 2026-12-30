#!/usr/bin/env bash
# Home Bar — First-time Linux setup
# Usage: cd ~/home-bar && bash deploy/setup.sh
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
SERVICE_FILE="$PROJECT_DIR/deploy/home-bar.service"

echo "=== Home Bar Setup ==="
echo "Project directory: $PROJECT_DIR"

# --- Python venv ---
echo ""
echo "--- Setting up Python virtual environment ---"
if [ ! -d "$PROJECT_DIR/venv" ]; then
    python3 -m venv "$PROJECT_DIR/venv"
    echo "Created venv"
else
    echo "venv already exists"
fi
"$PROJECT_DIR/venv/bin/pip" install --upgrade pip -q
"$PROJECT_DIR/venv/bin/pip" install -r "$PROJECT_DIR/requirements.txt" -q
echo "Python dependencies installed"

# --- Frontend build ---
echo ""
echo "--- Building frontend ---"
cd "$PROJECT_DIR/frontend"
npm install --silent
npm run build -- --emptyOutDir=false
echo "Frontend built"

# --- Environment file ---
echo ""
echo "--- Checking .env ---"
if [ ! -f "$PROJECT_DIR/.env" ]; then
    cp "$PROJECT_DIR/.env.production" "$PROJECT_DIR/.env"
    echo "Created .env from .env.production"
    echo "  Review and update LOCAL_IP if needed: $PROJECT_DIR/.env"
else
    echo ".env already exists — skipping (review manually if needed)"
fi

# --- Data directory ---
mkdir -p "$PROJECT_DIR/data"
mkdir -p "$PROJECT_DIR/logs"

# --- systemd service ---
echo ""
echo "--- Installing systemd service ---"
sudo cp "$SERVICE_FILE" /etc/systemd/system/home-bar.service
sudo systemctl daemon-reload
sudo systemctl enable home-bar
sudo systemctl start home-bar
echo "Service installed and started"

# --- sudoers rule for deploy automation ---
# Lets deploy.sh run `systemctl restart` + `daemon-reload` without a password,
# so `ssh anthony@host bash deploy/deploy.sh` works over non-interactive SSH.
echo ""
echo "--- Installing sudoers rule ---"
SUDOERS_SRC="$PROJECT_DIR/deploy/sudoers.d/home-bar"
sudo visudo -cf "$SUDOERS_SRC"  # syntax-check before install
sudo install -m 0440 -o root -g root "$SUDOERS_SRC" /etc/sudoers.d/home-bar
echo "Sudoers rule installed"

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
echo "=== Setup complete ==="
echo "Service:    systemctl status home-bar"
echo "Logs:       journalctl -u home-bar -f"
echo "Open port 8001 on the server's LAN address. Guest path is /menu."
echo "Set LOCAL_IP in the private .env for links shared from a loopback browser."
