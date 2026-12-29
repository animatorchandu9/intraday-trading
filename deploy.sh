#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/opt/nifty-algo"
BRANCH="${1:-main}"

cd "$APP_DIR"
git fetch origin "$BRANCH"
git checkout "$BRANCH"
git reset --hard "origin/$BRANCH"

if [ -d "$APP_DIR/.venv" ]; then
  "$APP_DIR/.venv/bin/pip" install -q -r "$APP_DIR/requirements.txt"
fi

"$APP_DIR/.venv/bin/python" -m py_compile config.py auth_bridge.py indicators.py strategy.py main.py

sudo systemctl daemon-reload
sudo systemctl restart nifty-algo.service
sudo systemctl status nifty-algo.service --no-pager
