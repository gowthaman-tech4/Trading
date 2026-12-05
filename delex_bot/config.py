"""Configuration, constants, endpoints, and strategy/risk parameters."""

import os
from datetime import timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))

# Project root directory (parent of delex_bot/)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUSH_CONFIG_FILE = os.path.join(BASE_DIR, "DelexCryptOSBot_push_config.json")
REPLAY_DIR = os.path.join(BASE_DIR, "DelexCryptOS_ReplayData")
os.makedirs(REPLAY_DIR, exist_ok=True)
PAPER_TAPE = os.path.join(REPLAY_DIR, "paper_market_tape.jsonl")

# Environments & Endpoints
PUBLIC_MARKET_URL = "https://api.india.delta.exchange"
PRODUCTION_URL = "https://api.india.delta.exchange"
WS_PUBLIC_URL = "wss://public-socket.india.delta.exchange"

ENVIRONMENTS = {
    "Public Market Data (Paper Trade)": {"mode": "Paper Trade", "url": PUBLIC_MARKET_URL},
    "Production (Live Trade)": {"mode": "Live Trade", "url": PRODUCTION_URL},
}
MODE_URL = {e["mode"]: e["url"] for e in ENVIRONMENTS.values()}
MODE_ENV = {e["mode"]: name for name, e in ENVIRONMENTS.items()}

# Strategy & Risk Constants (Frozen in v2.0.6)
LOT_BTC = 0.001
TARGET_DELTA = 0.20
MAX_MATCH_DELTA = 0.55
RATIO_LIMIT = 3.0
STRADDLE_MIN = 0.47
STRADDLE_MAX = 0.53
SL_FRACTION = 0.20
TP_FRACTION = 0.20
STRANGLE_TAKE_PROFIT_FRACTION = 0.30
STRANGLE_MAX_LOSS_FRACTION = 0.50
STRANGLE_PROFIT_LOCK_FRACTION = 0.80
FLY_TRAIL_FRACTION = 0.50

PROTECTION_MIN_BUFFER_USD = 1.0
PROTECTION_SPREAD_MULTIPLIER = 0.50
PROTECTION_MAX_BUFFER_USD = 10.0
PROTECTION_FLOOR_EARLY_PCT = 0.03
PROTECTION_MAX_EARLY_USD = 5.0
PROTECTION_LADDER = [(150.0, 0.75), (250.0, 0.85), (400.0, 0.90)]
PROTECTION_RISK_STOP_FRACTION = 0.50

# Operational & Safety Limits
DATA_WARN_SECONDS = 5
DATA_CRITICAL_SECONDS = 10
DATA_FAILURE_CRITICAL_COUNT = 3
LIVE_MAX_LOTS = 100
LIVE_TRADING_ENABLED = False  # v2.0.6 default: Live entries/automation locked pending acceptance tests
REST_FAILURE_BACKOFF = (2, 4, 8, 16, 30)
REQUEST_TIMEOUT = (3.5, 8.0)
POLL_SECONDS = 2
FAST_PROTECTION_SECONDS = 0.25
WS_QUOTE_MAX_AGE_SECONDS = 1.8
ORDER_RECONCILE_WAIT_SECONDS = 8.0

BOT_RELEASE = "v2.0.6"

COLUMNS = [
    "Date", "Contract", "Lot", "Delta In", "Entry Price",
    "Delta Out", "Exit Price", "Unrealised P&L", "Realised P&L",
    "Booked Profit", "Straddle", "Iron Fly",
]
