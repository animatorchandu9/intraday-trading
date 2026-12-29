import os

API_KEY = os.environ.get("KITE_API_KEY", "")
ACCESS_TOKEN = os.environ.get("KITE_ACCESS_TOKEN", "")

PAPER_TRADE = os.environ.get("PAPER_TRADE", "true").lower() == "true"
MAX_DAILY_LOSS = float(os.environ.get("MAX_DAILY_LOSS", "-5000.0"))
MAX_TRADES_PER_DAY = int(os.environ.get("MAX_TRADES_PER_DAY", "3"))
LOTS = int(os.environ.get("LOTS", "1"))

MIN_OPTION_PREMIUM = float(os.environ.get("MIN_OPTION_PREMIUM", "80.0"))
MAX_OPTION_PREMIUM = float(os.environ.get("MAX_OPTION_PREMIUM", "160.0"))
STRIKE_SCAN_RANGE = 8

ENTRY_START = "09:25"
ENTRY_END = "14:30"
FORCE_EXIT = "15:15"

MIN_CONFLUENCE_SCORE = 3
VOL_MULTIPLIER = 1.5
ZONE_TOLERANCE_PCT = 0.0015
SL_PCT_ON_OPTION = 0.20
TARGET_PCT_ON_OPTION = 0.40
