from __future__ import annotations

import os
from auth_bridge import get_kite_client


def init_kite_session() -> tuple[object, dict]:
    """Initialize KiteConnect via auth_bridge with one force-refresh retry."""
    kite = get_kite_client()
    try:
        profile = kite.profile()
    except Exception:
        kite = get_kite_client(force_refresh=True)
        profile = kite.profile()
    return kite, profile


def main() -> None:
    paper_trade = os.getenv("PAPER_TRADE", "true").strip().lower() == "true"
    auto_trade = os.getenv("KITE_AUTO_TRADE", "0").strip() == "1"
    kite, profile = init_kite_session()
    print(
        f"Kite session ready | user={profile.get('user_id')} "
        f"| PAPER_TRADE={paper_trade} | KITE_AUTO_TRADE={auto_trade}"
    )


if __name__ == "__main__":
    main()
