# Nifty Intraday Trading Bot

4-layer confluence Nifty options intraday bot wired to reuse session/token helpers from `subbaTrading` via `auth_bridge.py`.

## Quick Start (Local / Droplet)

1. Copy `.env.example` to `.env` and configure credentials (keep `PAPER_TRADE=true` during validation).
2. Store TOTP/API secrets and `.kite_creds.json` outside Git (e.g., `/opt/nifty-algo/.env` with `chmod 600`).
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Validate syntax and auth bridge:
   ```bash
   python -m py_compile config.py auth_bridge.py indicators.py strategy.py main.py
   ```
5. Deploy on DigitalOcean Droplet with `./deploy.sh main` and `nifty-algo.service`.
