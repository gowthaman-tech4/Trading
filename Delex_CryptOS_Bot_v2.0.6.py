"""
DelexCryptOSBot v2.0.6 — Live Reconciliation & Stabilisation

Delex Crypt Bot v2.0 — Delta Exchange India, BTCUSD options automation
Run: pip install -r requirements_v2.0.6.txt
     streamlit run DelexCryptOSBot_v2.0.6.py

Version 2.0.6 | 03-Dec-2026 (Live Reconciliation & Stabilisation)
- Compares acknowledgement, direct status, active-order and order-history records; a stale
  direct-status "open" response cannot override a terminal order-history record.
- Reconciles Live entry orders before recording a strategy leg; uses exchange-confirmed
  fill quantity and average fill price, and halts on uncertain or partial entry fills.
- Stores entry/exit order IDs, exchange fill quantities, fill prices and order states.
- Adds a read-only Live exchange snapshot for BTC positions and active orders, including
  exchange-reported open-position P&L fields when returned by the API.
- Blocks new Live trades when BTC positions/active BTC orders exist or saved reconciliation
  status is unresolved. Strategy and risk formulas are frozen.
- Corrects dashboard, state, diagnostics and Excel release metadata to v2.0.6.
- Live account testing is still required; this release does not certify production safety.

Version 2.0.5 | 02-Dec-2026 (Integrated Backtest Data Capture)
- Adds optional --backtest application flag; Backtest navigation is hidden by default.
- Paper mode records timestamped BTC spot and option-chain quote snapshots to JSONL.
- Adds a read-only Backtest workspace with recorded quote-tape inspection and replay navigation.
- Includes a Historical Backtest workspace that clearly reports the current source-data limitation;
  no historical option-chain engine replay is claimed in this foundation release.
- No strategy, order-routing, conversion-gate, target, stop, or protection formulas changed.

Version 2.0.4 | 02-Dec-2026 (Profit Preservation & Conversion Control)
- Adds a mandatory pre-conversion gate before any Straddle alignment or Iron Fly hedge order.
- Calculates net realized Strangle-phase P&L using phase-at-close accounting, then adds the
  conservative executable liquidation estimate for currently open Strangle legs.
- Estimates the immediate spread cost of the proposed long call/put wings and subtracts it
  from the conversion estimate before comparing against the protected floor.
- Conversion is allowed only when projected post-conversion liquidation P&L is at or above
  the protected floor (80% of positive Strangle realized P&L; zero floor otherwise).
- If the gate fails, no Straddle replacement or Iron Fly hedge is opened; the bot logs the
  decision and immediately initiates close-all for the remaining Strangle positions.
- Adds a Conversion Gate Audit worksheet and decision telemetry to the Excel archive.
- Existing entry selection, 3:1 premium adjustment, 30% target, Strangle loss stop,
  Iron Fly protection formulas and order reconciliation are otherwise retained.
- This is a new risk-management rule. It does not guarantee a profitable close or fill.

Version 2.0.3.2 | 02-Dec-2026 (Phase P&L Accounting & Protection Trace Fix)
- Corrects Strangle booked-profit accounting: all realized P&L from legs closed during the
  Strangle phase is included, including losing replacement/adjustment legs later tagged as
  straddle legs. Phase is captured at the time of close, not inferred from the final leg label.
- Stores a conversion-time Phase P&L Audit snapshot: Strangle realized P&L, 80% floor,
  Iron Fly open-leg liquidation estimate, arm level and conversion timestamp.
- Protection trace now records the freshly calculated floor/trigger and the actual decision;
  previously the trace row could contain prior-tick values and disagree with the exit log.
- Adds explicit conversion-floor-breach telemetry when the live liquidation estimate is
  already below the protected floor at conversion. A floor is a target estimate, not a guarantee.
- Adds Phase P&L Audit worksheet and v2.0.3.2 release metadata to new archive rows.
- Fixes are accounting/diagnostic/traceability only. Entry selection, 3:1 adjustment,
  conversion criteria, targets, thresholds and order routing are unchanged.

Version 2.0.3.1 | 02-Dec-2026 (Startup Initialization Hotfix)
- Fixes Engine initialization order: persisted state is loaded before protection_trace is read.
- Prevents AttributeError during Streamlit startup when creating Paper/Live Engine instances.
- Retains all v2.0.3 order reconciliation, position verification, protection telemetry and UI changes.
- No strategy rules, calculations, entry selection, adjustment, conversion, target or protection thresholds changed.

Version 2.0.3 | 02-Dec-2026 (Live Order Reconciliation & Protection Reliability)
- Versioned release copy of the v1.12 main bot source.
- Full-date timestamps in persisted execution activity.
- Adds a Strategy/Runtime Configuration Snapshot worksheet to trade archives.
- Updated release labels and Live-mode safety notice.
- Strategy calculations, entry selection, 3:1 adjustment, conversions, targets,
  risk stops, protection calculations, and execution sequencing intentionally unchanged.
- Live entry fill reconciliation remains incomplete; v2.0 does not claim full
  live-order lifecycle reconciliation. Verify orders and positions directly on Delta
  after uncertain acknowledgements, partial fills, worker interruptions, or recovery.

CHANGE HISTORY
------------

Version 2.0.3 | 02-Dec-2026 (Live Order Reconciliation & Protection Reliability)
- Adds exchange order-history and active-order lookup as fallback when GET /orders/{id}
  returns HTTP 404 or an uncertain response; HTTP 404 is not treated as proof of failure.
- Tracks cumulative filled quantity and average fill price, including partial fills;
  never resubmits a close order merely because its acknowledgement/status lookup is uncertain.
- Adds real-time BTC position snapshot verification and requires exchange-confirmed flat
  positions plus no relevant active orders before marking a Live trade CLOSED.
- Adds explicit EXIT_IN_PROGRESS, PARTIALLY_CLOSED, RECONCILIATION_REQUIRED,
  POSITION_STATUS_UNKNOWN and POSITION_FLAT_CONFIRMED operational states.
- Adds protection evaluation trace records and explicit quote-missing/stale skip telemetry.
- Derives REST/WebSocket health from actual timestamps and socket connectivity; stale data
  cannot be labelled FRESH/HEALTHY. UI reports last-success age and closed socket accurately.
- Reporting, reconciliation, monitoring and UI reliability changes only. Strategy selection,
  3:1 adjustment, Strangle/Straddle/Iron Fly conversion, targets and protection formulas frozen.
- Live order and position API behavior must be validated on the user's Delta India account;
  compile/synthetic tests do not certify live execution safety.


Version 2.0.2 | 01-Dec-2026 (Reporting & Traceability Fix)
- Corrects the Excel Configuration Snapshot release field to report v2.0.3.
- Adds a Run Diagnostics worksheet with one auditable row per completed trade set.
- Captures run ID, release, mode, expiry, lots, start/close times, exit reason,
  final realized P&L, quote-fallback use, market-data warnings, and exit health.
- Preserves prior diagnostics and configuration snapshots across workbook updates.
- Reporting/traceability-only change; strategy engine and trading rules unchanged.

Version 2.0.1 | 01-Dec-2026 (UI/UX Correction & Closed-Trade Flow)
- Reworked the closed-trade view into a concise completion summary with final P&L,
  flat-position confirmation, and a clear next-trade start control.
- Removed the oversized restart-only screen and returned to the normal Paper/Live
  tab workflow after a trade is closed; archived history remains downloadable.
- Corrected dashboard release labels, notification test text, and environment copy
  to consistently identify v2.0.1.
- Improved typography, spacing, responsive stacking, and control grouping.
- UI-only patch. No strategy, calculation, entry, conversion, target, risk guard,
  protection, order sequencing, or trade management logic intentionally changed.

Version 1.12 | 29-Nov-2026 (Professional Trading Dashboard Redesign)
- Refined application shell with professional product header, environment status badges,
  clearer navigation, and compact live overview panels.
- Added UI-only dashboard styling refinements for readability and responsive layouts.
- Paper/Live mode distinctions and existing control labels remain explicit.
- UI-only release: strategy, entry selection, adjustments, conversions, profit target,
  risk stops, protection, execution, and notification logic are unchanged.

Version 1.11 | 28-Nov-2026 (Phase 2 Dashboard Redesign)
- Redesigned the Streamlit dashboard presentation with a cleaner, modern dark trading-cockpit
  theme, clearer hierarchy, refined spacing, stronger status and P&L styling, and improved cards.
- Improved responsive behavior for narrower screens: KPI cards, tabs, buttons, data tables and
  layout spacing adapt for mobile/tablet monitoring.
- Refreshed the application header, environment/status presentation and navigation labels.
- UI-only release: strategy rules, entry selection, adjustments, straddle/Iron Fly conversion,
  profit target, risk stops, protection logic, order routing, execution and notifications unchanged.

Version 1.10 | 28-Nov-2026 (Push notification event-classifier hotfix)
- Added explicit BOT STARTED notification and broadened order-event matching to include Paper Trade
  simulated-order log lines. Notification event classification is more robust.

Version 1.10 | 28-Nov-2026 (Push Notification update)
- Added optional mobile push alerts through ntfy.sh (no Meta/WhatsApp account or SMS gateway).
- Dashboard configuration lets user set a private, hard-to-guess ntfy topic, save it locally,
  enable/disable alerts, and send a test notification.
- Sends asynchronous notifications for order actions, adjustment/conversion, profit target exits,
  risk exits, close-all/flat confirmation, bot start, order failures and critical data outages.
- Push delivery is best-effort and non-blocking; trading and risk logic do not depend on notification
  service availability. Public ntfy topics are discoverable if guessed; use a long random topic name.

Version 1.10 | 28-Nov-2026
- New separate early-profit strategy: Strangle auto-exit target reduced to 30% of the initial
  Strangle maximum-profit/initial-credit reference; checked before straddle alignment or 3:1
  adjustment, so the trade can exit early without reaching a Straddle.
- If the 30% target is not reached in the Strangle phase, the existing adjustment/Straddle/Iron Fly
  path continues. After conversion, a fixed overall liquidation-P&L target of 30% of the same
  initial reference is checked on both fast fresh WebSocket quotes and REST monitor snapshots.
- Existing profit-floor protection and pre-arm Iron Fly risk stop remain active as safety exits.
  The 30% profit goal is not guaranteed: risk exits, market-data outages, slippage and fills can
  cause a close below target or a loss.
- Strategy is packaged separately as DelexCryptBot_v1.10.py; v1.9 source is not overwritten.

Version 1.9 | 28-Nov-2026
- Removed payoff-chart market projection/calculation and dashboard rendering; chart is not required.
- Dashboard workspace now uses full width for the position ledger. Strategy/risk calculations remain.
- Performance: use a persistent requests.Session for REST calls to reuse HTTP connections.
- Reliability: set explicit connect/read timeout (3.5s/8s) rather than a single 15s timeout.
- Resilience: REST strategy ticks back off after failures (2, 4, 8, 16, then 30 seconds maximum);
  successful ticks reset the backoff. This avoids rapid repeated requests when API/DNS/network is down.
- Fast WebSocket protection checks continue on their own cadence during REST backoff for Iron Fly,
  but only with fresh quotes; this does not provide Strangle exits during data outage.
- Safety: enforce a hard Live-mode limit of 100 lots in UI and Engine.start; higher quantity is rejected.
  This limit is a guardrail, not a declaration that 100 lots is safe.
- UI: active-position data outages/degraded health get a prominent warning to verify positions/orders
  directly at Delta Exchange; the bot does not blindly submit exits using stale quotes.
- Added Strangle-phase maximum-loss exit: stop threshold = -50% of initial premium credit reference, evaluated on conservative executable liquidation P&L (shorts at ask). Cumulative realized adjustment P&L is included. This is a configurable policy threshold, not a guaranteed loss cap.
- Added Strangle stop telemetry to active UI and logs. The stop is evaluated before profit-target/adjustment/conversion decisions on REST monitor ticks.
- Strategy entry, 3:1 adjustment, straddle conversion, Iron Fly and profit-protection formulas unchanged.

Version 1.8 | 28-Nov-2026
- Corrected zero-floor behavior: when Strangle-stage booked P&L is zero/negative, profit protection
  is DISABLED until the Iron Fly profit-arm level is reached. A $5 buffer can no longer trigger
  an exit while no profit floor exists.
- Protection is now regime-based: (A) positive booked Strangle floor is protected immediately;
  (B) zero/nonpositive booked floor uses a separate Iron Fly arm, then creates a nonnegative
  profit floor and trails only gains beyond the arm. Trigger/buffer is not evaluated while floor=0.
- Reduced minimum early buffer from $5 to $1, capped spread buffer at $10, and capped
  floor-relative allowance at $5 (total early allowance <= $15).
- Added configurable risk cut at 50% of calculated Iron Fly max-loss before profit arm;
  this is a risk-stop, not a profit lock or guaranteed fill.
- Unified stream and REST protection state calculations to reduce logic divergence.
- Change is protection-only; entry, premium adjustment, straddle conversion, wings, and routing
  rules remain unchanged. Floors and risk stops are estimates; slippage/gaps can exceed them.

Version 1.7 | 27-Nov-2026
- Reworked post-Strangle profit protection after Paper Trade review showed the 1.6.2
  spread buffer could grow to $151.50 at 1,000 lots and an exit gap erased the locked floor.
- Protection buffer is now capped and reduced; the exit trigger uses a capped spread buffer
  plus a small floor-relative early-warning allowance (bounded), instead of uncapped spread cost.
- Faster protection loop (0.25 sec target), shorter quote-age acceptance, and 2-second REST
  monitoring cadence. Actual feed/network latency remains variable.
- Added a second hard protection condition at the locked floor (no buffer) and peak/floor
  telemetry for both fast stream and REST monitor paths.
- Added a protection-trigger single-flight latch to avoid concurrent duplicate close sequences.
- Updated retention tiers to 50% baseline, then 75% / 85% / 90% at $150 / $250 / $400 peak milestones.
- Added protection-gap/slippage warning telemetry. This is an estimate; floors are not guaranteed.
- Strategy entry/adjustment/conversion rules and order-routing modes are otherwise unchanged.

Version 1.6 | 27-Nov-2026
- Added public WebSocket ob_l1 option-chain feed with 1-second cached-quote protection checks;
  REST chain snapshots remain on a 5-second strategy cadence and fallback if stream unavailable.
- Added exit-state telemetry and explicit close initiation, per-leg close action logs, and
  position-flat confirmation reconciliation.
- Added persistent per-mode Excel trade ledger; each completed strategy is appended under a
  separator heading, with Position Ledger-compatible columns and a Final Profit row.
- After a completed trade, the dashboard clears strategy/ledger/activity content and shows only
  final P&L plus restart lot-size/expiry controls and the persistent Excel download.
- Added author metadata and updated profit-protection flow/SRS.

Version 1.5 | 27-Nov-2026
- Profit protection now evaluates conservative executable liquidation P&L (shorts at ask,
  long hedges at bid) rather than mark-only P&L.
- Added a dynamic spread-derived protection buffer with minimum floor buffer to trigger exit
  above the protected floor and reduce threshold overshoot.
- Added profit-lock ladder: 50%, 65%, 75%, and 85% retention tiers as combined net peaks
  cross configured milestones; parameters are provisional and require backtesting.
- Added market-data health telemetry (last-success timestamp, failure count, healthy/degraded/
  critical state) and blocks strategy adjustments/entries while data is stale.
- Close-all snapshots chain once, submits reduce-only Live closing orders, checks order status,
  attempts cancellation of unfilled GTC orders, and closes short positions before long hedges.
  Full/partial close fills are accounted for; unconfirmed exits stop the worker for manual
  reconciliation. Live entry-order fill tracking remains an outstanding limitation.
- Redesigned profit-protection dashboard with liquidation P&L, mark P&L, floor, trigger,
  buffer, high-water mark, arm status, and market-data health.
- Corrected the UI label for the 60% Strangle auto-exit target.

Version 1.4 | 26-Nov-2026
- UI-only redesign: refreshed terminal header, configuration cards, connection status, bot controls,
  strategy metrics, monitor, history and chart layout. Strategy engine/rules/constants unchanged.

Version 1.3 | 26-Nov-2026
- Added automatic Strangle profit-taking at 60% of initial premium maximum-profit reference.
  This exit is checked before straddle conversion so a profitable strangle can finish without
  being exposed to the later Iron Fly stage.
- Replaced the Iron Fly stop-loss based on a fraction of max-loss with a profit-protection
  floor: 80% of booked Strangle profit (never intended to give the strangle gain back).
- Added post-conversion high-water tracking and a trailing floor: after the 20% Iron Fly
  max-profit floor arms, trail 50% of additional gains; floor never drops below the locked
  Strangle-profit protection floor.
- Stop-loss/profit-floor exit uses the combined realized + open-leg P&L and logs both
  the protected floor and high-water mark.
- Added atomic/retry file persistence for Paper/Live logs and state to reduce Windows
  temporary-file replacement collisions (WinError 5) and concurrent write corruption.

Version 1.2 | 26-Nov-2026
- Lot size minimum/step 10; removed Delta Target UI; updated Stop Bot confirmation and
  completed-trade retention; removed ITM alignment restriction; updated Iron Fly monitoring.

Version 1.1 | 22-Nov-2026
- Added premium-balanced entry, straddle alignment, Iron Fly hedges, stop-loss/profit-floor
  monitoring and dashboard metrics.

Version 1.0 | 22-Nov-2026
- Initial Paper/Live Streamlit bot, Delta API integration, strategy engine, local state/logs,
  trade table and Excel export.

SAFETY
------
Paper Trade simulates fills. Live Trade submits production orders and involves real risk.
v2.0.3 adds close-order status/history/active-order reconciliation and final position verification.
Entry-order lifecycle recovery and unattended cloud failover still require separate validation.
Never assume a close is complete unless the exchange position snapshot and active-order check
confirm flat. This software cannot guarantee execution, maximum profit or prevent losses.
"""
import hashlib, hmac, io, json, math, os, threading, time, tempfile, sys
from datetime import datetime, timedelta, timezone, time as dtime

import numpy as np
import pandas as pd
import requests
import streamlit as st

IST = timezone(timedelta(hours=5, minutes=30))

# ---- optional mobile push notifications via ntfy.sh (best-effort, non-blocking)
PUSH_CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "DelexCryptOSBot_push_config.json")
PUSH_TOPIC = ""
PUSH_ENABLED = False

def _load_push_config():
    global PUSH_TOPIC, PUSH_ENABLED
    try:
        with open(PUSH_CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        PUSH_TOPIC = str(cfg.get("topic", "")).strip()
        PUSH_ENABLED = bool(cfg.get("enabled", False))
    except Exception:
        PUSH_TOPIC, PUSH_ENABLED = "", False


def _valid_push_topic(topic):
    topic = str(topic or "").strip()
    return 8 <= len(topic) <= 128 and all(ch.isalnum() or ch in "-_" for ch in topic)


def _save_push_config(topic, enabled):
    global PUSH_TOPIC, PUSH_ENABLED
    PUSH_TOPIC, PUSH_ENABLED = str(topic or "").strip(), bool(enabled)
    try:
        tmp = PUSH_CONFIG_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"topic": PUSH_TOPIC, "enabled": PUSH_ENABLED}, f, indent=2)
        os.replace(tmp, PUSH_CONFIG_FILE)
        return None
    except Exception as e:
        return str(e)


def _push_send(topic, title, message, priority=3, tags=None):
    """Send ntfy push in a daemon thread; failure must never affect trading."""
    topic = str(topic or "").strip()
    if not topic:
        return
    def worker():
        try:
            url = "https://ntfy.sh/" + topic
            headers = {"Title": title[:100], "Priority": str(priority), "Tags": ",".join(tags or ["chart_with_upwards_trend"]), "Content-Type": "text/plain; charset=utf-8"}
            response = requests.post(url, data=message.encode("utf-8"), headers=headers, timeout=(2.5, 4.0))
            response.raise_for_status()
        except Exception as exc:
            print(f"PUSH NOTIFICATION FAILED (non-blocking): {exc}", flush=True)
    threading.Thread(target=worker, daemon=True, name="DelexPushNotify").start()


def _notify_event(logmsg, mode):
    """Whitelist important strategy log events; ignore routine monitor chatter."""
    if not PUSH_ENABLED or not PUSH_TOPIC:
        return
    m = str(logmsg)
    title, priority, tags = None, 3, ["chart_with_upwards_trend"]
    if "BOT STARTED" in m:
        title, priority, tags = "DelexCryptBot · Bot Started", 4, ["rocket"]
    elif m.startswith(("S C-", "S P-", "B C-", "B P-")):
        if "exit:" in m or "reduce_only" in m:
            title, tags = "DelexCryptBot · Exit Fill", ["checkered_flag"]
        else:
            title, tags = "DelexCryptBot · Order", ["money_with_wings"]
    elif "Premium Ratio" in m and "adjusting" in m:
        title, tags = "DelexCryptBot · Adjustment", ["arrows_counterclockwise"]
    elif "Straddle formed" in m or "Iron fly formed" in m:
        title, tags = "DelexCryptBot · Strategy Conversion", ["white_check_mark"]
    elif "OVERALL PROFIT TARGET EXIT" in m or "PROFIT TARGET EXIT" in m:
        title, priority, tags = "DelexCryptBot · Profit Target Exit", 5, ["tada", "white_check_mark"]
    elif "MAX-LOSS EXIT" in m or "PROTECTION EXIT" in m or "RISK EXIT" in m:
        title, priority, tags = "DelexCryptBot · Risk Exit", 5, ["warning"]
    elif "CLOSE ALL INITIATED" in m:
        title, priority, tags = "DelexCryptBot · Closing Positions", 4, ["warning"]
    elif "POSITION FLAT CONFIRMED" in m or "CLOSED ALL (" in m:
        title, priority, tags = "DelexCryptBot · Positions Closed", 5, ["white_check_mark"]
    elif "ORDER FAILED" in m or "LIVE CLOSE UNCONFIRMED" in m or "PARTIAL/UNCONFIRMED" in m:
        title, priority, tags = "DelexCryptBot · Order Error", 5, ["rotating_light"]
    elif "MARKET DATA CRITICAL" in m or "MARKET DATA CRITICAL:" in m:
        title, priority, tags = "DelexCryptBot · Data Warning", 4, ["warning"]
    elif "BOT STOPPED" in m or "PUBLIC WEBSOCKET" in m:
        title, tags = "DelexCryptBot · Bot Status", ["information_source"]
    if title:
        text = f"Mode: {mode}\nTime: {stamp()} IST\n{m}"
        _push_send(PUSH_TOPIC, title, text, priority, tags)

_load_push_config()

# ---- both modes read public market data from Delta India's public API.
# Paper Trade simulates fills locally and NEVER submits exchange orders.
# Live Trade uses the same production host with authenticated order endpoints.
PUBLIC_MARKET_URL = "https://api.india.delta.exchange"
PRODUCTION_URL = "https://api.india.delta.exchange"
ENVIRONMENTS = {
    "Public Market Data (Paper Trade)": {"mode": "Paper Trade", "url": PUBLIC_MARKET_URL},
    "Production (Live Trade)": {"mode": "Live Trade", "url": PRODUCTION_URL},
}
MODE_URL = {e["mode"]: e["url"] for e in ENVIRONMENTS.values()}
MODE_ENV = {e["mode"]: name for name, e in ENVIRONMENTS.items()}

LOT_BTC = 0.001                      # 1 option contract = 0.001 BTC (verify on the exchange)
TARGET_DELTA, MAX_MATCH_DELTA = 0.20, 0.55
RATIO_LIMIT = 3.0                    # Rule 2: premium ratio limit (3 : 1)
STRADDLE_MIN, STRADDLE_MAX = 0.47, 0.53   # Rule 3
SL_FRACTION, TP_FRACTION = 0.20, 0.20  # 20% Iron Fly profit-floor reference
STRANGLE_TAKE_PROFIT_FRACTION = 0.30   # auto-exit at 30% of initial Strangle max-profit reference (v1.10)
STRANGLE_MAX_LOSS_FRACTION = 0.50      # exit when net executable P&L <= -50% of initial credit reference
STRANGLE_PROFIT_LOCK_FRACTION = 0.80   # lock 80% of booked SGL profit at Iron Fly conversion
FLY_TRAIL_FRACTION = 0.50              # trail 50% of profit gained beyond the armed floor
PROTECTION_MIN_BUFFER_USD = 1.0         # reduced minimum trigger allowance; only used when a positive floor exists
PROTECTION_SPREAD_MULTIPLIER = 0.50      # reduced spread allowance (not a guaranteed slippage estimate)
PROTECTION_MAX_BUFFER_USD = 10.0         # cap spread allowance
PROTECTION_FLOOR_EARLY_PCT = 0.03        # small early-warning amount above floor
PROTECTION_MAX_EARLY_USD = 5.0           # cap floor-relative early warning
PROTECTION_LADDER = [(150.0, 0.75), (250.0, 0.85), (400.0, 0.90)]  # peak USD -> retained fraction
PROTECTION_RISK_STOP_FRACTION = 0.50  # pre-arm risk stop at 50% of calculated max-loss


def conversion_gate_passes(projected_liquidation_pnl, protected_floor, tolerance=1e-9):
    """Strict conversion rule: projected executable P&L must preserve the floor."""
    return float(projected_liquidation_pnl) + float(tolerance) >= max(0.0, float(protected_floor))
DATA_WARN_SECONDS = 5
DATA_CRITICAL_SECONDS = 10
DATA_FAILURE_CRITICAL_COUNT = 3
LIVE_MAX_LOTS = 100                 # safety guard; not a safe-size recommendation
LIVE_TRADING_ENABLED = False       # v2.0.6 default: Live entries/automation remain locked pending acceptance tests
REST_FAILURE_BACKOFF = (2, 4, 8, 16, 30)
REQUEST_TIMEOUT = (3.5, 8.0)          # connect timeout, read timeout (seconds)
POLL_SECONDS = 2                    # full REST chain / strategy cadence (faster risk fallback)
FAST_PROTECTION_SECONDS = 0.25        # target cached WebSocket protection-check cadence
WS_QUOTE_MAX_AGE_SECONDS = 1.8        # stale stream quotes are not trusted for fast protection
ORDER_RECONCILE_WAIT_SECONDS = 8.0
WS_PUBLIC_URL = "wss://public-socket.india.delta.exchange"
BOT_RELEASE = "v2.0.6"
COLUMNS = ["Date", "Contract", "Lot", "Delta In", "Entry Price", "Delta Out", "Exit Price", "Unrealised P&L",
           "Realised P&L", "Booked Profit", "Straddle", "Iron Fly"]


# ------------------------------------------------------------------ helpers
def now_ist():
    return datetime.now(IST)


def stamp():
    return f"{now_ist():%Y-%m-%d:%H:%M:%S}"


def default_expiry():  # zero DTE; after 17:30 IST the next day's expiry
    n = now_ist()
    return n.date() if n.time() < dtime(17, 30) else n.date() + timedelta(days=1)


def effective_expiry(d):
    n = now_ist()
    if d <= n.date() and n.time() >= dtime(17, 30):
        d = n.date() + timedelta(days=1)
    return d.strftime("%d-%m-%Y")


def expiry_dt(exp):
    return datetime.strptime(exp, "%d-%m-%Y").replace(hour=17, minute=30, tzinfo=IST)


def money(v):
    return f"-${abs(v):.2f}" if v < 0 else f"${v:.2f}"


def pnl_s(v):
    return f"{'-' if v < 0 else '+'}${abs(v):.2f}"


def intrinsic(kind, K, S):
    return np.maximum(S - K, 0) if kind == "C" else np.maximum(K - S, 0)


def pnl_curve(legs, booked, xs):
    tot = np.full(len(xs), float(booked))
    for l in legs:
        sign = -1 if l["side"] == "S" else 1
        tot += sign * (intrinsic(l["kind"], l["strike"], xs) - l["entry"]) * l["lots"] * LOT_BTC
    return tot


# ------------------------------------------------------------------ Delta Exchange client
class Delta:
    def __init__(self, key="", secret="", base_url=PRODUCTION_URL):
        self.key, self.secret, self.base_url = key, secret, base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json", "Content-Type": "application/json", "User-Agent": "delex-crypt-os-bot"})

    def _req(self, method, path, params=None, body=None, auth=False):
        qs = "?" + "&".join(f"{k}={v}" for k, v in params.items()) if params else ""
        payload = json.dumps(body) if body else ""
        h = {}
        if auth:
            ts = str(int(time.time()))
            sig = hmac.new(self.secret.encode(), (method + ts + path + qs + payload).encode(), hashlib.sha256).hexdigest()
            h.update({"api-key": self.key, "timestamp": ts, "signature": sig})
        r = self.session.request(method, self.base_url + path + qs, data=payload or None, headers=h, timeout=REQUEST_TIMEOUT)
        if not r.ok:
            raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
        return r.json()

    def wallet_balances(self):
        return self._req("GET", "/v2/wallet/balances", auth=True)

    def check_login(self):
        return self.wallet_balances()

    def spot(self):
        t = self._req("GET", "/v2/tickers/BTCUSD")["result"]
        return float(t.get("spot_price") or t["mark_price"])

    def chain(self, expiry):
        raw = self._req("GET", "/v2/tickers", {"contract_types": "call_options,put_options",
                                               "underlying_asset_symbols": "BTC", "expiry_date": expiry})["result"]
        rows = []
        for t in raw:
            g, q, sym = t.get("greeks") or {}, t.get("quotes") or {}, t["symbol"]
            if g.get("delta") is None or sym[0] not in "CP":
                continue
            mark = float(t["mark_price"])
            rows.append(dict(sym=sym, kind=sym[0], strike=float(sym.split("-")[2]), delta=float(g["delta"]), mark=mark,
                             bid=float(q.get("best_bid") or 0) or mark, ask=float(q.get("best_ask") or 0) or mark))
        return rows

    def order(self, symbol, side, lots, price, reduce_only=False):
        return self._req("POST", "/v2/orders", body={
            "product_symbol": symbol, "size": int(lots), "side": side, "order_type": "limit_order",
            "limit_price": str(round(price, 1)), "time_in_force": "gtc", "reduce_only": bool(reduce_only)}, auth=True)

    def order_status(self, order_id):
        return self._req("GET", f"/v2/orders/{order_id}", auth=True)

    def cancel_order(self, order_id):
        return self._req("DELETE", f"/v2/orders/{order_id}", auth=True)

    def active_orders(self, page_size=50):
        return self._req("GET", "/v2/orders", {"page_size": min(50, int(page_size))}, auth=True)

    def order_history(self, page_size=50, after=None):
        # Delta India history endpoint uses cursor pagination; page_size is capped at 50.
        params = {"page_size": min(50, int(page_size))}
        if after:
            params["after"] = after
        return self._req("GET", "/v2/orders/history", params, auth=True)

    def positions(self, underlying="BTC"):
        # Real-time endpoint remains authoritative for flat/non-flat checks.
        return self._req("GET", "/v2/positions", {"underlying_asset_symbol": underlying}, auth=True)

    def positions_margined(self):
        # Rich option P&L/margin fields may lag the real-time positions endpoint by up to 10s.
        return self._req("GET", "/v2/positions/margined", {"contract_types": "call_options,put_options"}, auth=True)


class OrderError(Exception):
    pass


class PublicOptionFeed:
    """Optional public ob_l1 stream for spot and a selected BTC options expiry chain.

    Stream is price-only; REST chain remains the authoritative source for contract metadata,
    deltas, and fallback. If websocket-client is unavailable or the feed is stale, REST polling
    remains active and the fast protection check refuses stale quotes.
    """
    def __init__(self, expiry):
        self.expiry = expiry
        self.quotes = {}
        self.last_message = None
        self.last_error = ""
        self.stop_event = threading.Event()
        self.thread = None
        self.ws = None
        self.enabled = False

    def start(self):
        try:
            import websocket  # websocket-client package
        except Exception as e:
            self.last_error = f"websocket-client not installed: {e}"
            return False
        self.enabled = True
        self.thread = threading.Thread(target=self._run, daemon=True, name="DelexPublicWS")
        self.thread.start()
        return True

    def _run(self):
        try:
            import websocket
        except Exception as e:
            self.last_error = str(e)
            return
        date_token = datetime.strptime(self.expiry, "%d-%m-%Y").strftime("%d%m%y")
        chain_symbol = f"BTC-{date_token}"
        symbols = ["BTCUSD", chain_symbol]
        def on_open(ws):
            ws.send(json.dumps({"type":"subscribe","payload":{"channels":[{"name":"ob_l1","symbols":symbols}]}}))
        def on_message(ws, message):
            try:
                msg = json.loads(message)
                if msg.get("type") == "ob_l1" and msg.get("sy"):
                    self.quotes[msg["sy"]] = {"bid":float(msg.get("bp") or 0),"ask":float(msg.get("ap") or 0),"ts":time.time()}
                    self.last_message=time.time()
            except Exception as e:
                self.last_error=f"feed parse error: {e}"
        def on_error(ws, error):
            self.last_error=str(error)
        def on_close(ws, code, message):
            self.last_error=f"socket closed {code}: {message}"
        while not self.stop_event.is_set():
            try:
                self.ws=websocket.WebSocketApp(WS_PUBLIC_URL,on_open=on_open,on_message=on_message,on_error=on_error,on_close=on_close)
                self.ws.run_forever(ping_interval=25,ping_timeout=5)
            except Exception as e:
                self.last_error=str(e)
            if not self.stop_event.wait(4):
                continue

    def fresh_quote(self, symbol, max_age=WS_QUOTE_MAX_AGE_SECONDS):
        q=self.quotes.get(symbol)
        if q and time.time()-q.get("ts",0)<=max_age and q.get("bid",0)>0 and q.get("ask",0)>0:
            return q
        return None

    def stop(self):
        self.stop_event.set()
        try:
            if self.ws: self.ws.close()
        except Exception: pass


# ------------------------------------------------------------------ Paper quote-tape recorder (read-only replay source)
REPLAY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "DelexCryptOS_ReplayData")
os.makedirs(REPLAY_DIR, exist_ok=True)
PAPER_TAPE = os.path.join(REPLAY_DIR, "paper_market_tape.jsonl")

def _record_paper_market_snapshot(spot, chain, expiry):
    """Append one timestamped public-market snapshot; never used by strategy decisions."""
    try:
        payload = {
            "schema": "delexcryptos.quote_tape.v1",
            "timestamp_ist": now_ist().isoformat(),
            "spot": float(spot),
            "expiry": str(expiry),
            "options": [
                {k: r.get(k) for k in ("sym", "kind", "strike", "delta", "bid", "ask", "mark", "oi", "volume") if k in r}
                for r in chain.values()
            ],
        }
        with open(PAPER_TAPE, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False, default=str, separators=(",", ":")) + "\n")
    except Exception:
        # Recorder failure must never interrupt Paper strategy monitoring.
        pass


def _load_quote_tape(uploaded):
    rows=[]
    raw=uploaded.getvalue().decode("utf-8-sig", errors="replace")
    for line_no, line in enumerate(raw.splitlines(), 1):
        if not line.strip():
            continue
        try:
            item=json.loads(line)
            if item.get("schema") == "delexcryptos.quote_tape.v1" and isinstance(item.get("options"), list):
                rows.append(item)
        except Exception:
            continue
    return rows

# ------------------------------------------------------------------ engine (strategy + state + log)
def new_state():
    return {"phase": "idle", "mode": "", "expiry": "", "lots": 0, "legs": [], "final": None,
            "straddle": "", "fly": "", "nps": None, "sl": None, "tp": None, "fly_max_profit": None, "fly_max_loss": None, "fly_breakeven": [], "tp_armed": False, "completed_phase": "", "initial_strangle_max_profit": None, "locked_strangle_floor": 0.0, "active_profit_floor": 0.0, "fly_net_peak": 0.0, "protection_trigger": 0.0, "protection_buffer": 0.0, "data_health": "UNKNOWN", "data_failures": 0, "last_data_success": None, "data_health_note": "No market data yet", "trade_heading": "", "excel_archived": False, "exit_state": "IDLE", "protection_exit_latched": False, "reconciliation_status": "IDLE", "protection_trace": [], "phase_audit": [], "conversion_gate_audit": []}


class Engine:
    _persist_lock = threading.RLock()
    def __init__(self, mode):
        self.mode, self.connected = mode, False
        self.base_url, self.env_name = MODE_URL[mode], MODE_ENV[mode]   # Public data for Paper; authenticated production for Live
        self.client, self.th, self.stop = None, None, threading.Event()
        tag = "Paper" if mode == "Paper Trade" else "Live"
        self.state_file = f"DelexCryptOS_{tag}_state.json"
        self.log_json, self.log_txt = f"DelexCryptOS_{tag}_log.json", f"DelexCryptOS_{tag}_log.txt"
        self.trade_xlsx = f"DelexCryptOS_{tag}_Trades.xlsx"
        self.spot, self.marks, self.last_adjust = 0.0, {}, 0.0
        self.last_chain, self.last_data_success, self.data_failures = {}, None, 0
        self.feed = None
        self.wallet_snapshot = None
        self.wallet_last_success = None
        self.wallet_last_attempt = 0.0
        self.wallet_api_status = "NOT CONNECTED"
        self.wallet_api_error = ""
        self.exchange_snapshot = None
        self.exchange_snapshot_at = None
        self.exchange_snapshot_error = ""
        self.exchange_snapshot_attempt = 0.0
        self.data_health, self.data_health_note = "UNKNOWN", "No market data yet"
        # Load persisted state before accessing any state-backed attributes.
        self.s = json.load(open(self.state_file, encoding="utf-8")) if os.path.exists(self.state_file) else new_state()
        if not isinstance(self.s, dict):
            self.s = new_state()
        self.s.setdefault("phase_audit", [])
        trace = self.s.get("protection_trace", [])
        self.protection_trace = trace if isinstance(trace, list) else []
        self.last_protection_skip_log = 0.0
        self.sets = json.load(open(self.log_json, encoding="utf-8")) if os.path.exists(self.log_json) else []
        # Upgrade active v1.5 state: recover current trade-set heading from its log group.
        if self.s.get("phase") in ("strangle", "ironfly") and not self.s.get("trade_heading") and self.sets:
            self.s["trade_heading"] = self.sets[0].get("heading", "")
            self.s["excel_archived"] = False
            self.save_state()

    # ---- connection: Paper uses public unauthenticated market data; Live requires production credentials.
    def connect(self, key="", secret=""):
        if self.running():
            return "Stop the bot before connecting again."
        if self.mode == "Paper Trade":
            client = Delta("", "", self.base_url)
            try:
                # Public endpoints only: no API key, secret, wallet or order authentication.
                client.spot()
            except Exception as e:
                self.connected = False
                return f"Public market-data connection failed ({self.base_url}): {e}"
            self.client, self.connected = client, True
            return None

        if not (key and secret):
            return "Production API Key and Secret Key are required for Live Trade."
        client = Delta(key, secret, self.base_url)
        try:
            client.check_login()
            client.spot()
        except Exception as e:
            self.connected = False
            return f"Production connection failed ({self.base_url}): {e}. Check your Live API credentials and permissions."
        self.client, self.connected = client, True
        return None

    def running(self):
        return self.th is not None and self.th.is_alive()

    # ---- log (cumulative, newest first, one heading per strangle)
    def _atomic_write(self, path, data, encoding="utf-8"):
        directory = os.path.dirname(os.path.abspath(path))
        last_error = None
        with self._persist_lock:
            for attempt in range(5):
                tmp = os.path.join(directory, f".{os.path.basename(path)}.{os.getpid()}.{threading.get_ident()}.{attempt}.tmp")
                try:
                    with open(tmp, "w", encoding=encoding) as f:
                        f.write(data)
                        f.flush()
                        os.fsync(f.fileno())
                    os.replace(tmp, path)
                    return
                except PermissionError as e:
                    last_error = e
                    try:
                        if os.path.exists(tmp): os.remove(tmp)
                    except OSError:
                        pass
                    time.sleep(0.08 * (attempt + 1))
            raise last_error

    def _save_log(self):
        self._atomic_write(self.log_json, json.dumps(self.sets, indent=1))
        text = "".join(st_["heading"] + "\n" + "\n".join("   " + x for x in st_["lines"]) + "\n\n" for st_ in self.sets)
        self._atomic_write(self.log_txt, text)

    def new_set(self, heading):
        if BOT_RELEASE not in heading:
            heading = f"{heading} · {BOT_RELEASE}"
        self.sets.insert(0, {"heading": heading, "lines": []})
        self.s["trade_heading"] = heading
        self.s["excel_archived"] = False
        self._save_log()

    def log(self, msg):
        if not self.sets:
            self.sets.insert(0, {"heading": "General", "lines": []})
        line = f"{now_ist():%Y-%m-%d %H:%M:%S} IST  {msg}"
        self.sets[0]["lines"].insert(0, line)
        print(line, flush=True)
        self._save_log()
        try:
            _notify_event(msg, self.mode)
        except Exception as notify_err:
            print(f"PUSH CLASSIFIER ERROR (non-blocking): {notify_err}", flush=True)

    def save_state(self):
        self.s["bot_release"] = BOT_RELEASE
        self._atomic_write(self.state_file, json.dumps(self.s, indent=1))

    # ---- order routing: Paper fills are simulated locally; only Live submits production orders.
    def _send(self, side, sym, lots, price, reduce_only=False):
        if self.mode == "Paper Trade":
            self.log(f"PAPER SIMULATED {side} {sym} · {lots} lots @ {price:.1f} (no exchange order sent)")
            return None
        if not LIVE_TRADING_ENABLED and not reduce_only:
            raise OrderError("Live order placement is locked in v2.0.6. Reduce-only closing orders remain available; complete acceptance tests and explicitly unlock Live first.")
        try:
            return self.client.order(sym, "sell" if side == "S" else "buy", lots, price, reduce_only=reduce_only)
        except Exception as e:
            raise OrderError(f"{sym}: {e}")

    def open_leg(self, side, row, why):
        requested_lots = int(self.s["lots"])
        price = round(row["ask"] if side == "B" else row["bid"], 1)
        response = self._send(side, row["sym"], requested_lots, price)
        actual_lots, actual_price, audit = requested_lots, price, {}
        if self.mode == "Live Trade":
            result = response.get("result", response) if isinstance(response, dict) else {}
            order_id = result.get("id") or result.get("order_id")
            if not order_id:
                self.s.update(phase="strangle", reconciliation_status="RECONCILIATION_REQUIRED", exit_state="RECONCILIATION_REQUIRED")
                self.log(f"LIVE ENTRY ACKNOWLEDGEMENT UNCERTAIN {row['sym']}: no order ID; no retry or second leg submitted.")
                self.save_state()
                raise OrderError(f"{row['sym']}: entry acknowledgement has no order ID")
            status, source, last_error = None, "", ""
            deadline = time.time() + ORDER_RECONCILE_WAIT_SECONDS
            while time.time() < deadline:
                try:
                    status, source = self._lookup_order_reconciled(order_id, initial=result)
                    d = self._order_fill_details(status, requested_lots)
                    if d["filled"] >= requested_lots or d["state"] in ("closed", "cancelled", "rejected", "expired"):
                        break
                except Exception as exc:
                    last_error = str(exc)
                time.sleep(0.5)
            if status is None:
                self.s.update(phase="strangle", reconciliation_status="RECONCILIATION_REQUIRED", exit_state="RECONCILIATION_REQUIRED")
                self.log(f"LIVE ENTRY RECONCILIATION REQUIRED {order_id}: {last_error}; no second leg submitted.")
                self.save_state()
                raise OrderError(f"{row['sym']}: entry order {order_id} unresolved")
            d = self._order_fill_details(status, requested_lots)
            filled, state = d["filled"], d["state"]
            if filled < requested_lots and state not in ("closed", "cancelled", "rejected", "expired"):
                try:
                    self.client.cancel_order(order_id)
                except Exception as exc:
                    self.log(f"LIVE ENTRY CANCEL RESULT {order_id}: {exc}; checking order history")
                try:
                    status, source = self._lookup_order_reconciled(order_id)
                    d = self._order_fill_details(status, requested_lots)
                    filled, state = d["filled"], d["state"]
                except Exception as exc:
                    self.s.update(phase="strangle", reconciliation_status="RECONCILIATION_REQUIRED", exit_state="RECONCILIATION_REQUIRED")
                    self.log(f"LIVE ENTRY CANCEL/HISTORY UNRESOLVED {order_id}: {exc}; no retry.")
                    self.save_state()
                    raise OrderError(f"{row['sym']}: entry order remains unresolved")
            if filled <= 0:
                unresolved = state not in ("cancelled", "rejected", "expired")
                self.s.update(reconciliation_status="RECONCILIATION_REQUIRED" if unresolved else "IDLE",
                              exit_state="RECONCILIATION_REQUIRED" if unresolved else "IDLE")
                self.log(f"LIVE ENTRY NOT FILLED {row['sym']} · order {order_id} · state={state}; no strategy leg recorded.")
                self.save_state()
                raise OrderError(f"{row['sym']}: entry order {order_id} was not filled")
            if d["avg_price"] is None:
                self.s.update(phase="strangle", reconciliation_status="RECONCILIATION_REQUIRED", exit_state="RECONCILIATION_REQUIRED")
                self.log(f"LIVE ENTRY FILL PRICE MISSING {order_id}: {filled} filled; refusing requested-price substitution.")
                self.save_state()
                raise OrderError(f"{row['sym']}: exchange reports fills but no average fill price")
            actual_lots, actual_price = filled, d["avg_price"]
            audit = {"entry_order_id": str(order_id), "entry_requested_lots": requested_lots,
                     "entry_filled_lots": filled, "entry_fill_price": actual_price,
                     "entry_order_state": state, "entry_order_source": source,
                     "entry_commission": d["commission"]}
        leg = dict(side=side, kind=row["kind"], strike=row["strike"], sym=row["sym"], lots=actual_lots,
                   requested_lots=requested_lots, delta_in=row["delta"], entry=actual_price, t_in=stamp(),
                   delta_out=None, exit=None, t_out=None, straddle="", fly="",
                   phase_at_entry=str(self.s.get("phase", "strangle")), phase_at_exit=None, **audit)
        self.s["legs"].append(leg)
        self.marks[row["sym"]] = row["mark"]
        self.log(f"{side} {row['kind']}-{row['strike']:.0f} @ {money(actual_price * leg['lots'] * LOT_BTC)}  ({why})" +
                 (f" · exchange fill {actual_lots}/{requested_lots}" if self.mode == "Live Trade" else ""))
        if self.mode == "Live Trade" and actual_lots < requested_lots:
            self.s.update(phase="strangle", reconciliation_status="PARTIALLY_FILLED", exit_state="RECONCILIATION_REQUIRED")
            self.log(f"LIVE ENTRY PARTIAL {row['sym']} · {actual_lots}/{requested_lots} filled; strategy halted before next leg.")
            self.save_state()
            raise OrderError(f"{row['sym']}: partial entry fill {actual_lots}/{requested_lots}; no second leg submitted")
        self.save_state()
        return leg

    def close_leg(self, leg, row, why):
        lots_to_close = int(leg.get("lots", 0) - leg.get("closed_lots", 0))
        if lots_to_close <= 0:
            return
        price = round(row["ask"] if leg["side"] == "S" else row["bid"], 1)
        closing_side = "B" if leg["side"] == "S" else "S"
        if self.mode == "Paper Trade":
            self._send(closing_side, leg["sym"], lots_to_close, price, reduce_only=True)
            leg.update(exit=price, t_out=stamp(), delta_out=row.get("delta", 0.0), closed_lots=int(leg["lots"]), phase_at_exit=str(self.s.get("phase", "strangle")))
            self.log(f"{closing_side} {leg['kind']}-{leg['strike']:.0f} @ "
                     f"{money(price * lots_to_close * LOT_BTC)}  (exit: {why}, P&L {pnl_s(self.leg_pnl(leg))})")
            return

        self.s["reconciliation_status"]="EXIT_IN_PROGRESS"
        self.save_state()
        response = self._send(closing_side, leg["sym"], lots_to_close, price, reduce_only=True)
        result = response.get("result", response) if isinstance(response, dict) else {}
        order_id = result.get("id") or result.get("order_id")
        if not order_id:
            self.s["reconciliation_status"]="RECONCILIATION_REQUIRED"
            self.log(f"LIVE CLOSE ACKNOWLEDGEMENT UNCERTAIN {leg['sym']}: no order ID; no duplicate close submitted. Verify exchange orders/positions.")
            raise OrderError(f"{leg['sym']}: close acknowledgement has no order ID")

        status, source = None, ""
        deadline=time.time()+ORDER_RECONCILE_WAIT_SECONDS
        last_error=""
        while time.time()<deadline:
            try:
                status,source=self._lookup_order_reconciled(order_id, initial=result)
                break
            except Exception as exc:
                last_error=str(exc)
                time.sleep(0.6)
        if status is None:
            self.s["reconciliation_status"]="RECONCILIATION_REQUIRED"
            self.log(f"LIVE ORDER RECONCILIATION REQUIRED {order_id}: {last_error}; order was NOT resubmitted.")
            raise OrderError(f"{leg['sym']}: order {order_id} unresolved; no duplicate order sent")

        state=str(status.get("state", "")).lower()
        size=int(float(status.get("size") or lots_to_close))
        unfilled=status.get("unfilled_size")
        filled_raw=status.get("filled_size")
        if filled_raw is not None:
            filled=max(0,min(lots_to_close,int(float(filled_raw))))
        elif unfilled is not None:
            filled=max(0,min(lots_to_close,lots_to_close-int(float(unfilled))))
        elif state=="closed":
            filled=lots_to_close
        else:
            filled=0
        avg_fill=status.get("average_fill_price") or status.get("avg_fill_price") or status.get("fill_price")
        # A terminal history record can report closed with zero unfilled but omit filled_size.
        if state=="closed" and unfilled in (None,0,"0") and filled==0:
            filled=lots_to_close
        if filled>0 and avg_fill not in (None,""):
            avg_fill=float(avg_fill)
            previous_closed=int(leg.get("closed_lots",0))
            previous_avg=float(leg.get("partial_exit_price") or 0.0)
            total_closed=previous_closed+filled
            leg["partial_exit_price"]=(previous_avg*previous_closed+avg_fill*filled)/total_closed
            leg["closed_lots"]=total_closed
            if total_closed>=int(leg["lots"]):
                leg.update(exit=leg["partial_exit_price"],t_out=stamp(),delta_out=row.get("delta",0.0),phase_at_exit=str(self.s.get("phase", "strangle")))
        elif filled>0:
            self.s["reconciliation_status"]="RECONCILIATION_REQUIRED"
            self.log(f"LIVE FILL PRICE MISSING {order_id}: filled {filled}, refusing to fabricate realised P&L.")
            raise OrderError(f"{leg['sym']}: exchange reports fills but no average fill price")

        if filled<lots_to_close:
            # Cancel only a still-active order; then re-query history. Never place a second close blindly.
            if state not in ("closed","cancelled","rejected","expired"):
                try:
                    self.client.cancel_order(order_id)
                except Exception as exc:
                    self.log(f"LIVE CANCEL REQUEST RESULT {order_id}: {exc}; reconciling original order via history")
                try:
                    status,source=self._lookup_order_reconciled(order_id)
                    state=str(status.get("state","")).lower()
                    unfilled=status.get("unfilled_size")
                    filled_raw=status.get("filled_size")
                    if filled_raw is not None: final_filled=int(float(filled_raw))
                    elif unfilled is not None: final_filled=lots_to_close-int(float(unfilled))
                    elif state=="closed": final_filled=lots_to_close
                    else: final_filled=filled
                    avg2=status.get("average_fill_price") or status.get("avg_fill_price") or status.get("fill_price")
                    if final_filled>filled and avg2 not in (None,""):
                        # Exchange average_fill_price is cumulative for this order, not the incremental tail.
                        avg2=float(avg2)
                        total=previous_closed_before_order+final_filled
                        leg["partial_exit_price"]=(previous_avg_before_order*previous_closed_before_order+avg2*final_filled)/total
                        leg["closed_lots"]=total
                        if total>=int(leg["lots"]): leg.update(exit=leg["partial_exit_price"],t_out=stamp(),delta_out=row.get("delta",0.0),phase_at_exit=str(self.s.get("phase", "strangle")))
                        filled=final_filled
                except Exception as exc:
                    self.s["reconciliation_status"]="RECONCILIATION_REQUIRED"
                    self.log(f"LIVE CANCEL/HISTORY RECONCILIATION REQUIRED {order_id}: {exc}")
                    raise OrderError(f"{leg['sym']}: original order {order_id} remains unresolved")
        if filled<lots_to_close:
            self.s["reconciliation_status"]="PARTIALLY_CLOSED" if filled else "RECONCILIATION_REQUIRED"
            self.log(f"LIVE CLOSE PARTIAL {leg['sym']} · order {order_id} · filled {filled}/{lots_to_close} · state={state} · source={source}; strategy halted; no duplicate close")
            raise OrderError(f"{leg['sym']}: partial/unconfirmed close order {order_id}, filled {filled}/{lots_to_close}")
        leg["exit_order_id"] = str(order_id)
        leg["exit_filled_lots"] = int(filled)
        leg["exit_fill_price"] = float(leg.get("partial_exit_price") or avg_fill or 0.0)
        leg["exit_order_state"] = state
        leg["exit_order_source"] = source
        fee_raw = status.get("paid_commission") or status.get("commission")
        try: leg["exit_commission"] = float(fee_raw) if fee_raw not in (None, "") else None
        except (TypeError, ValueError): leg["exit_commission"] = None
        self.save_state()
        self.log(f"LIVE CLOSE RECONCILED {closing_side} {leg['kind']}-{leg['strike']:.0f} · order {order_id} · {filled} lots · source={source} · exit: {why} · P&L {pnl_s(self.leg_pnl(leg))}")

    @staticmethod
    def _api_rows(payload):
        result = payload.get("result", payload) if isinstance(payload, dict) else payload
        if isinstance(result, dict):
            for key in ("orders", "positions", "data"):
                if isinstance(result.get(key), list):
                    return result[key]
            return [result]
        return result if isinstance(result, list) else []

    @staticmethod
    def _order_fill_details(order, requested_size=None):
        order = order if isinstance(order, dict) else {}
        state = str(order.get("state") or order.get("status") or "").lower()
        try:
            size = max(0, int(float(order.get("size") or requested_size or 0)))
        except (TypeError, ValueError):
            size = int(requested_size or 0)
        filled_raw, unfilled_raw = order.get("filled_size"), order.get("unfilled_size")
        if filled_raw not in (None, ""):
            filled = max(0, int(float(filled_raw)))
        elif unfilled_raw not in (None, ""):
            filled = max(0, size - int(float(unfilled_raw)))
        elif state == "closed":
            filled = size
        else:
            filled = 0
        raw = order.get("average_fill_price") or order.get("avg_fill_price") or order.get("average_price") or order.get("fill_price")
        try:
            avg = float(raw) if raw not in (None, "") else None
        except (TypeError, ValueError):
            avg = None
        fee_raw = order.get("paid_commission") or order.get("commission")
        try:
            fee = float(fee_raw) if fee_raw not in (None, "") else None
        except (TypeError, ValueError):
            fee = None
        return {"state": state, "size": size, "filled": filled, "unfilled": max(0, size-filled),
                "avg_price": avg, "commission": fee}

    def _lookup_order_reconciled(self, order_id, initial=None):
        """Compare all available records; terminal history beats stale direct 'open' status."""
        candidates, errors = [], []
        def add(payload, source):
            candidate = payload.get("result", payload) if isinstance(payload, dict) else payload
            if isinstance(candidate, list):
                for item in candidate: add(item, source)
                return
            if not isinstance(candidate, dict) or not candidate: return
            candidate_id = candidate.get("id") or candidate.get("order_id")
            if candidate_id is not None and str(candidate_id) == str(order_id):
                candidates.append((candidate, source))
        if isinstance(initial, dict): add(initial, "ACK")
        for method, source in (("order_status", "DIRECT_STATUS"), ("active_orders", "ACTIVE_ORDERS")):
            try:
                payload = getattr(self.client, method)(order_id) if method == "order_status" else getattr(self.client, method)()
                add(payload, source)
            except Exception as exc:
                errors.append(f"{source.lower()}: {exc}")
        try:
            history_payload = self.client.order_history()
            add(history_payload, "ORDER_HISTORY")
            # Follow the documented cursor for a bounded number of pages if the order is not found.
            for _ in range(2):
                found_history = any(src == "ORDER_HISTORY" for _, src in candidates)
                meta = history_payload.get("meta", {}) if isinstance(history_payload, dict) else {}
                cursor = meta.get("after") if isinstance(meta, dict) else None
                if found_history or not cursor:
                    break
                history_payload = self.client.order_history(after=cursor)
                add(history_payload, "ORDER_HISTORY")
        except Exception as exc:
            errors.append(f"order_history: {exc}")
        if not candidates:
            raise OrderError(f"order {order_id} not yet reconciled ({'; '.join(errors) or 'not found in exchange responses'})")
        terminal = {"closed", "cancelled", "rejected", "expired"}
        def rank(item):
            order, source = item
            d = self._order_fill_details(order)
            score = 1000 if d["state"] in terminal else 0
            if d["filled"] > 0: score += 200 + min(d["filled"], 100000)/100000
            if d["avg_price"] is not None: score += 50
            score += {"ORDER_HISTORY":30,"ACTIVE_ORDERS":20,"DIRECT_STATUS":10}.get(source,0)
            return score, str(order.get("updated_at") or order.get("created_at") or "")
        best, source = max(candidates, key=rank)
        return best, source

    def refresh_exchange_snapshot(self, force=False):
        """Read-only BTC account snapshot. /v2/positions is used for real-time flat checks."""
        if self.mode != "Live Trade" or not self.connected or not self.client:
            self.exchange_snapshot_error = "Live account is not connected"
            return None
        if not force and time.time() - self.exchange_snapshot_attempt < 5:
            return self.exchange_snapshot
        self.exchange_snapshot_attempt = time.time()
        try:
            basic = self._api_rows(self.client.positions("BTC"))
            try:
                rich = self._api_rows(self.client.positions_margined())
                rich_by_symbol = {str(x.get("product_symbol") or x.get("symbol") or ""): x for x in rich
                                  if str(x.get("product_symbol") or x.get("symbol") or "").upper().startswith(("C-BTC-", "P-BTC-"))}
            except Exception:
                rich_by_symbol = {}
            positions = []
            unknown_nonflat = []
            for row in basic:
                sym = str(row.get("product_symbol") or row.get("symbol") or row.get("contract_symbol") or "")
                item = dict(row)
                if sym in rich_by_symbol: item.update(rich_by_symbol[sym])
                if sym:
                    positions.append(item)
                elif int(float(row.get("size") or row.get("position_size") or 0)) != 0:
                    unknown_nonflat.append(item)
            # If the fast endpoint omits contract identity, show the richer option rows but
            # retain an explicit unknown flag; never interpret an unidentifiable nonzero row as flat.
            if unknown_nonflat:
                known = {str(x.get("product_symbol") or x.get("symbol") or "") for x in positions}
                for item in rich_by_symbol.values():
                    sym = str(item.get("product_symbol") or item.get("symbol") or "")
                    if sym and sym not in known: positions.append(dict(item))
            active_all = self._api_rows(self.client.active_orders())
            active = [x for x in active_all if str(x.get("product_symbol") or x.get("symbol") or "").upper().startswith(("C-BTC-", "P-BTC-", "BTCUSD"))]
            self.exchange_snapshot = {"positions":positions,"active_orders":active,
                "position_count":sum(1 for x in positions if int(float(x.get("size") or 0)) != 0),
                "active_order_count":len(active),"active_order_count_all":len(active_all),
                "position_identity_unknown":bool(unknown_nonflat),"unknown_position_rows":unknown_nonflat}
            self.exchange_snapshot_at = now_ist()
            self.exchange_snapshot_error = ""
            self.s["exchange_snapshot_at"] = self.exchange_snapshot_at.strftime("%Y-%m-%d %H:%M:%S IST")
            self.s["exchange_snapshot_position_count"] = self.exchange_snapshot["position_count"]
            self.s["exchange_snapshot_active_order_count"] = len(active)
            if self.s.get("phase") in ("strangle", "ironfly"):
                expected = {x["sym"]: (int(x.get("lots",0))-int(x.get("closed_lots",0))) * (-1 if x.get("side")=="S" else 1)
                            for x in self.open_legs()}
                actual = {str(x.get("product_symbol") or x.get("symbol") or ""): int(float(x.get("size") or 0))
                          for x in positions if int(float(x.get("size") or 0)) != 0}
                if actual == expected and not active and not unknown_nonflat:
                    self.s["reconciliation_status"] = "POSITION_MATCH_CONFIRMED"
                    self.s["exit_state"] = "MONITORING"
                else:
                    self.s["reconciliation_status"] = "RECONCILIATION_REQUIRED"
                    self.s["exit_state"] = "RECONCILIATION_REQUIRED"
            self.save_state()
            return self.exchange_snapshot
        except Exception as exc:
            self.exchange_snapshot_error = str(exc)
            return None

    def _position_sizes_for_symbols(self, symbols):
        payload=self.client.positions("BTC")
        rows=self._api_rows(payload)
        sizes={sym:0 for sym in symbols}
        for row in rows:
            sym=str(row.get("product_symbol") or row.get("symbol") or row.get("contract_symbol") or "")
            raw=row.get("size", row.get("position_size", 0))
            try: row_size=int(float(raw or 0))
            except (TypeError,ValueError): raise OrderError(f"Invalid position size returned for {sym or 'unknown contract'}: {raw!r}")
            if not sym and row_size != 0:
                raise OrderError(f"Exchange returned a nonzero BTC position without a contract symbol (size={row_size}); refusing to confirm flat.")
            if sym in sizes:
                sizes[sym]=row_size
        return sizes

    def _record_protection_trace(self, source, decision, net_exec=None, floor=None, trigger=None, quote_health=None, detail=""):
        row={"time_ist":stamp(),"source":source,"decision":decision,
             "liquidation_pnl":None if net_exec is None else round(float(net_exec),4),
             "protected_floor":None if floor is None else round(float(floor),4),
             "trigger":None if trigger is None else round(float(trigger),4),
             "quote_health":quote_health or "UNKNOWN","detail":str(detail)[:500]}
        trace=self.s.setdefault("protection_trace",[])
        trace.append(row)
        if len(trace)>3000: del trace[:-3000]
        self.protection_trace=trace

    def leg_pnl(self, l):
        if l.get("exit") is not None:
            v = l["exit"]
            return (v - l["entry"]) * (-1 if l["side"] == "S" else 1) * l["lots"] * LOT_BTC
        closed_lots = int(l.get("closed_lots", 0))
        open_lots = max(0, int(l["lots"])-closed_lots)
        realized = 0.0
        if closed_lots:
            v_closed = float(l.get("partial_exit_price") or l["entry"])
            realized = (v_closed-l["entry"]) * (-1 if l["side"] == "S" else 1) * closed_lots * LOT_BTC
        v_open = self.marks.get(l["sym"], l["entry"])
        open_pnl = (v_open-l["entry"]) * (-1 if l["side"] == "S" else 1) * open_lots * LOT_BTC
        return realized + open_pnl

    def net_pnl(self):
        return sum(self.leg_pnl(l) for l in self.s["legs"])

    def exchange_fee_summary(self):
        """Return fees only when every completed Live leg has both order commissions."""
        if self.mode != "Live Trade" or not self.s.get("legs"):
            return None
        fees = 0.0
        missing = []
        for leg in self.s.get("legs", []):
            if leg.get("entry_commission") is None:
                missing.append(f"{leg.get('sym')}: entry fee")
            else:
                fees += float(leg["entry_commission"])
            if leg.get("exit") is not None:
                if leg.get("exit_commission") is None:
                    missing.append(f"{leg.get('sym')}: exit fee")
                else:
                    fees += float(leg["exit_commission"])
        return {"fees": fees, "complete": not missing, "missing": missing}

    def data_age_seconds(self):
        return 999999.0 if self.last_data_success is None else max(0.0, time.time() - self.last_data_success)

    def data_health_snapshot(self):
        age = self.data_age_seconds()
        if self.last_data_success is None:
            status = "UNKNOWN"
        elif age >= DATA_CRITICAL_SECONDS or self.data_failures >= DATA_FAILURE_CRITICAL_COUNT:
            status = "CRITICAL"
        elif age >= DATA_WARN_SECONDS or self.data_failures:
            status = "DEGRADED"
        else:
            status = "HEALTHY"
        return status, age, self.data_failures

    def refresh_wallet_snapshot(self, force=False):
        """Read authenticated Live wallet metrics; refresh at most every 5 seconds."""
        if self.mode != "Live Trade":
            return None
        if not self.connected or not self.client:
            self.wallet_api_status = "NOT CONNECTED"
            return None
        if not force and time.time() - self.wallet_last_attempt < 5:
            return self.wallet_snapshot
        self.wallet_last_attempt = time.time()
        try:
            response = self.client.wallet_balances()
            if isinstance(response, dict) and response.get("success") is False:
                raise RuntimeError(str(response.get("error") or "Wallet API reported unsuccessful response"))
            rows = response.get("result", []) if isinstance(response, dict) else []
            if not isinstance(rows, list) or not rows:
                raise RuntimeError("Wallet balances API returned no wallet rows.")
            # Prefer USD settlement wallet; otherwise use the first wallet and disclose its asset.
            wallet = next((r for r in rows if str(r.get("asset_symbol", "")).upper() == "USD"), rows[0])
            self.wallet_snapshot = {
                "asset": str(wallet.get("asset_symbol") or "UNKNOWN"),
                "available_balance": float(wallet["available_balance"]) if wallet.get("available_balance") not in (None, "") else None,
                "order_margin": float(wallet["order_margin"]) if wallet.get("order_margin") not in (None, "") else None,
                "balance": float(wallet["balance"]) if wallet.get("balance") not in (None, "") else None,
                "position_margin": float(wallet["position_margin"]) if wallet.get("position_margin") not in (None, "") else None,
            }
            self.wallet_last_success = now_ist()
            self.wallet_api_status = "CONNECTED · OK"
            self.wallet_api_error = ""
            return self.wallet_snapshot
        except Exception as exc:
            self.wallet_api_status = "API ERROR"
            self.wallet_api_error = str(exc)
            return self.wallet_snapshot

    def liquidation_net_pnl(self, chain=None):
        """Conservative executable close estimate: shorts close at ask; longs close at bid."""
        chain = chain or self.last_chain or {}
        total = 0.0
        for leg in self.s["legs"]:
            if leg.get("exit") is not None:
                total += self.leg_pnl(leg)
                continue
            row = chain.get(leg["sym"])
            if not row:
                mark = self.marks.get(leg["sym"], leg["entry"])
                close_px = mark
            else:
                close_px = row["ask"] if leg["side"] == "S" else row["bid"]
            total += (close_px - leg["entry"]) * (-1 if leg["side"] == "S" else 1) * leg["lots"] * LOT_BTC
        return total

    def protection_buffer(self, chain=None):
        """Bounded spread allowance; it is never a trigger by itself when the floor is zero."""
        chain = chain or self.last_chain or {}
        estimated = 0.0
        for leg in self.open_legs():
            row = chain.get(leg["sym"])
            if row:
                spread = max(0.0, float(row.get("ask", 0)) - float(row.get("bid", 0)))
                estimated += spread * leg["lots"] * LOT_BTC * PROTECTION_SPREAD_MULTIPLIER
        return min(PROTECTION_MAX_BUFFER_USD, max(PROTECTION_MIN_BUFFER_USD, estimated))

    def protection_state(self, net_exec, net_mark, chain=None):
        """Shared stream/REST protection state. No profit trigger is active without a positive floor."""
        s = self.s
        locked = max(0.0, float(s.get("locked_strangle_floor") or 0.0))
        arm = float(s.get("tp") or 0.0)
        peak = max(float(s.get("fly_net_peak", net_exec)), float(net_exec))
        armed = bool(s.get("tp_armed", False))
        floor = locked
        if armed:
            retain = FLY_TRAIL_FRACTION
            for milestone, retention in PROTECTION_LADDER:
                if peak >= milestone:
                    retain = retention
            # When no booked Strangle profit exists, start by locking 50% of the
            # arm level, then retain the configured fraction of gains beyond arm.
            base_floor = arm if locked > 0 else max(0.0, arm * FLY_TRAIL_FRACTION)
            floor = max(locked, base_floor + max(0.0, peak - arm) * retain)
        # Trigger only when a real positive floor exists. Zero-floor state cannot
        # create an artificial +$1/+5 profit-protection threshold.
        total_allowance = 0.0
        trigger = None
        if floor > 0:
            spread_buffer = self.protection_buffer(chain)
            floor_allowance = min(PROTECTION_MAX_EARLY_USD,
                                 max(0.0, floor) * PROTECTION_FLOOR_EARLY_PCT)
            total_allowance = min(15.0, spread_buffer + floor_allowance)
            trigger = floor + total_allowance
        # Pre-arm risk stop only; use half the calculated max-loss as a configurable
        # cutoff, and skip if max-loss value is not available.
        max_loss = max(0.0, float(s.get("fly_max_loss") or 0.0))
        risk_stop = -max_loss * PROTECTION_RISK_STOP_FRACTION if max_loss > 0 and not armed else None
        return {"peak": peak, "floor": floor, "trigger": trigger,
                "allowance": total_allowance, "armed": armed, "risk_stop": risk_stop,
                "net_mark": net_mark, "net_exec": net_exec}

    def open_legs(self):
        return [l for l in self.s["legs"] if l["exit"] is None]

    # ---- start / stop
    def start(self, lots, exp_date):
        if not self.connected:
            return "Not connected. Connect in the Config tab first."
        if self.mode == "Live Trade" and not LIVE_TRADING_ENABLED:
            return "Live automated trading is locked in v2.0.6. Use Paper mode for testing; Live account inspection and reduce-only manual closing remain available."
        if self.mode == "Live Trade" and int(lots) > LIVE_MAX_LOTS:
            return f"Live Trade lot limit is {LIVE_MAX_LOTS} lots. Larger size is blocked."
        s = self.s
        if self.mode == "Live Trade":
            snapshot = self.refresh_exchange_snapshot(force=True)
            if not snapshot:
                return f"Live start blocked: exchange state unavailable ({self.exchange_snapshot_error or 'unknown error'})."
            open_positions = [x for x in snapshot.get("positions", []) if int(float(x.get("size") or 0)) != 0]
            open_orders = snapshot.get("active_orders", [])
            active_saved_trade = s.get("phase") in ("strangle", "ironfly")
            if active_saved_trade:
                if open_orders or s.get("reconciliation_status") != "POSITION_MATCH_CONFIRMED":
                    return "Saved Live trade is not safe to resume. Confirm that all exchange positions match the saved strategy legs and that no BTC orders remain active."
            else:
                if s.get("reconciliation_status") in ("RECONCILIATION_REQUIRED", "POSITION_STATUS_UNKNOWN", "PARTIALLY_CLOSED", "PARTIALLY_FILLED"):
                    return "Live reconciliation is unresolved. Inspect the Exchange Reconciliation panel before starting a new trade."
                if open_positions or open_orders:
                    return f"Live start blocked: exchange reports {len(open_positions)} open BTC position(s) and {len(open_orders)} active order(s). Reconcile first."
        if s["phase"] in ("idle", "closed"):
            self.s = new_state()
            self.s.update(mode=self.mode, lots=int(lots), expiry=effective_expiry(exp_date))
        elif s["mode"] != self.mode:
            return f"Open {s['mode']} positions exist. Connect to {s['mode']}, or use Close All Position first."
        self.stop.clear()
        self.feed = PublicOptionFeed(self.s["expiry"])
        if self.feed.start():
            self.log(f"PUBLIC WEBSOCKET STARTED · ob_l1 subscribed to BTCUSD and BTC-{datetime.strptime(self.s['expiry'], '%d-%m-%Y').strftime('%d%m%y')}")
        else:
            self.log(f"PUBLIC WEBSOCKET UNAVAILABLE · REST fallback active · {self.feed.last_error}")
        self.log(f"BOT STARTED · {BOT_RELEASE} · {self.mode} · expiry {self.s["expiry"]} · {int(lots)} lots")
        if not PUSH_ENABLED or not PUSH_TOPIC:
            print("PUSH ALERTS INACTIVE: enable push notifications and save the topic in Configuration.", flush=True)
        self.th = threading.Thread(target=self._loop, daemon=True)
        self.th.start()
        return None

    def _loop(self):
        next_full_tick = 0.0
        failure_streak = 0
        retry_delay = POLL_SECONDS
        while not self.stop.is_set():
            try:
                if self.s.get("phase") == "ironfly":
                    self.fast_protection_check()
                if time.monotonic() >= next_full_tick:
                    self.tick()
                    failure_streak = 0
                    retry_delay = POLL_SECONDS
                    next_full_tick = time.monotonic() + POLL_SECONDS
            except OrderError as e:
                self.save_state()
                self.log(f"ORDER FAILED, bot stopped (no retry): {e}. Check open positions on the exchange.")
                break
            except Exception as e:
                failure_streak += 1
                age = self.data_age_seconds()
                self.data_health = "CRITICAL" if failure_streak >= DATA_FAILURE_CRITICAL_COUNT or age >= DATA_CRITICAL_SECONDS else "DEGRADED"
                self.data_health_note = f"Market-data failure {failure_streak}; last success {age:.1f}s ago; REST retry in {retry_delay}s"
                self.s.update(data_health=self.data_health, data_failures=failure_streak,
                              data_health_note=self.data_health_note)
                if failure_streak == 1 or failure_streak >= DATA_FAILURE_CRITICAL_COUNT:
                    self.log(f"MARKET DATA {self.data_health}: {e}; {self.data_health_note}. New entries/adjustments blocked; verify risk manually if Live.")
                self.save_state()
                next_full_tick = time.monotonic() + retry_delay
                retry_delay = REST_FAILURE_BACKOFF[min(failure_streak - 1, len(REST_FAILURE_BACKOFF) - 1)]
            self.stop.wait(FAST_PROTECTION_SECONDS)

    def tick(self):
        now, ph = now_ist(), self.s["phase"]
        if ph == "idle":
            self.enter()
        elif ph in ("strangle", "ironfly"):
            self.monitor(now)
        else:
            self.stop.set()

    def _market(self):
        rows = self.client.chain(self.s["expiry"])
        self.spot = self.client.spot()
        ch = {r["sym"]: r for r in rows}
        if self.feed:
            for sym, row in ch.items():
                q=self.feed.fresh_quote(sym)
                if q:
                    row["bid"], row["ask"] = q["bid"], q["ask"]
        self.marks.update({k: v["mark"] for k, v in ch.items()})
        self.last_chain = ch
        if self.mode == "Paper Trade":
            _record_paper_market_snapshot(self.spot, ch, self.s.get("expiry", ""))
        self.last_data_success = time.time()
        self.data_failures = 0
        self.data_health, self.data_health_note = "HEALTHY", "Market data updated successfully"
        self.s.update(data_health=self.data_health, data_failures=0,
                      last_data_success=stamp(), data_health_note=self.data_health_note)
        return rows, ch

    # ---- Rule 1: entry
    def enter(self):
        s = self.s
        rows, _ = self._market()
        calls = [r for r in rows if r["kind"] == "C" and r["delta"] > 0]
        puts = [r for r in rows if r["kind"] == "P" and r["delta"] < 0]
        if not calls or not puts:
            raise RuntimeError(f"No options found for expiry {s['expiry']}")
        c20 = min(calls, key=lambda r: abs(r["delta"] - TARGET_DELTA))
        p20 = min(puts, key=lambda r: abs(-r["delta"] - TARGET_DELTA))
        anchor, other = (c20, p20) if c20["bid"] >= p20["bid"] else (p20, c20)
        # SRS v1.1 BR-001: among contracts of the opposite option type, choose
        # the bid premium nearest to the anchor. Do not impose an extra delta band.
        pool = [r for r in rows if r["kind"] == other["kind"]]
        match = min(pool or [other], key=lambda r: abs(r["bid"] - anchor["bid"]))
        n = sum(1 for x in self.sets if x["heading"].startswith("TRADE SET")) + 1
        heading = f"TRADE SET #{n} · {stamp()} · {s['mode']} ({self.env_name}) · Expiry {s['expiry']} · {s['lots']} lots"
        self.new_set(heading)
        s["trade_heading"] = heading
        s["trade_started_at"] = now_ist().strftime("%Y-%m-%d %H:%M:%S IST")
        s["trade_run_id"] = heading.split(" · ")[0] + " | " + heading.split(" · ")[1]
        s["exit_state"] = "MONITORING"
        self.open_leg("S", anchor, "Entry: Anchor Strike,The bigger premium")
        self.open_leg("S", match, "Entry: Other Strike closer anchor premium")
        # Initial strangle maximum profit reference: premium collected at first entry.
        s["initial_strangle_max_profit"] = (anchor["bid"] + match["bid"]) * s["lots"] * LOT_BTC
        s["strangle_initial_credit"] = float(s["initial_strangle_max_profit"])
        s["overall_profit_target"] = STRANGLE_TAKE_PROFIT_FRACTION * float(s["initial_strangle_max_profit"])
        self.log(f"OVERALL PROFIT TARGET SET · {pnl_s(s["overall_profit_target"])} ({STRANGLE_TAKE_PROFIT_FRACTION:.0%} of initial Strangle max-profit reference) · target is not guaranteed")
        s["strangle_loss_stop"] = -STRANGLE_MAX_LOSS_FRACTION * float(s["strangle_initial_credit"])
        self.log(f"STRANGLE RISK STOP SET · initial credit reference {pnl_s(s["strangle_initial_credit"])} · stop {pnl_s(s["strangle_loss_stop"])} ({STRANGLE_MAX_LOSS_FRACTION:.0%} of credit) · not guaranteed")
        s["phase"] = "strangle"
        self.save_state()

    def fast_protection_check(self):
        """Fast cached-stream check; only acts if every open leg has a fresh L1 quote."""
        if not self.open_legs() or self.s.get("phase") != "ironfly":
            return
        if not self.feed:
            self._record_protection_trace("WEBSOCKET", "SKIPPED", quote_health="UNAVAILABLE", detail="No public option feed; REST monitor remains fallback")
            return
        chain=dict(self.last_chain or {})
        for leg in self.open_legs():
            q=self.feed.fresh_quote(leg["sym"])
            if not q or leg["sym"] not in chain:
                detail=f"Missing/stale quote for {leg['sym']}"
                self._record_protection_trace("WEBSOCKET", "SKIPPED", quote_health="STALE_OR_MISSING", detail=detail)
                if time.time()-self.last_protection_skip_log>5:
                    self.log(f"PROTECTION CHECK SKIPPED · {detail}; REST monitor fallback required")
                    self.last_protection_skip_log=time.time()
                self.save_state()
                return
            row=dict(chain[leg["sym"]]); row.update(bid=q["bid"],ask=q["ask"])
            chain[leg["sym"]]=row
        net_mark=self.net_pnl(); net_exec=self.liquidation_net_pnl(chain)
        overall_target=float(self.s.get("overall_profit_target") or 0.0)
        if overall_target > 0 and net_exec >= overall_target and not self.s.get("protection_exit_latched",False):
            self.s["protection_exit_latched"]=True
            self.log(f"V1.10 OVERALL PROFIT TARGET EXIT · stream liquidation estimate {pnl_s(net_exec)} >= target {pnl_s(overall_target)}")
            self.close_all(f"v1.10 overall profit target reached on stream ({pnl_s(net_exec)} >= {pnl_s(overall_target)}; 30% of initial reference)")
            return
        state=self.protection_state(net_exec,net_mark,chain)
        self.s.update(fly_net_peak=state["peak"], active_profit_floor=state["floor"],
            protection_trigger=state["trigger"] or 0.0, protection_buffer=state["allowance"],
            mark_net_pnl=net_mark, liquidation_net_pnl=net_exec,
            stream_protection_checked=stamp(), stream_health="FRESH")
        reason=None
        if not self.s.get("protection_exit_latched",False):
            if state["trigger"] is not None and net_exec<=state["trigger"]:
                reason="profit floor trigger"
            elif state["risk_stop"] is not None and net_exec<=state["risk_stop"]:
                reason="pre-arm risk stop"
        # Arm is evaluated after exits, so reaching arm never causes an exit from a
        # stale/zero-floor trigger in the same pass.
        if not self.s.get("tp_armed",False) and net_exec>=float(self.s.get("tp",0.0)):
            self.s["tp_armed"]=True; self.s["fly_net_peak"]=max(state["peak"],net_exec)
            self.log(f"STREAM PROFIT ARM · liquidation net {pnl_s(net_exec)} reached arm {pnl_s(float(self.s.get('tp',0.0)))}")
        self._record_protection_trace("WEBSOCKET", "EXIT_TRIGGERED" if reason else ("ARMED" if self.s.get("tp_armed") else "CHECKED"), net_exec, state["floor"], state["trigger"], "FRESH", f"{reason or 'No exit'}; allowance={state['allowance']:.4f}; risk_stop={state['risk_stop']}")
        if reason:
            self.s["protection_exit_latched"]=True
            self.log(f"STREAM PROTECTION EXIT · {reason} · net {pnl_s(net_exec)}; floor {pnl_s(state['floor'])}; trigger {pnl_s(state['trigger'] if state['trigger'] is not None else 0.0)}; allowance {pnl_s(state['allowance'])}")
            self.close_all(f"Stream {reason} (net {pnl_s(net_exec)}; protected floor {pnl_s(state['floor'])}; trigger {pnl_s(state['trigger'] if state['trigger'] is not None else 0.0)}; allowance {pnl_s(state['allowance'])})")
            return
        self.save_state()

    # ---- monitoring (Rules 2, 3, 4)
    def monitor(self, now):
        s = self.s
        if now >= expiry_dt(s["expiry"]):
            return self.settle()
        rows, ch = self._market()
        open_ = self.open_legs()
        if any(l["sym"] not in ch for l in open_):
            return
        if s["phase"] == "strangle":
            shorts = [l for l in open_ if l["side"] == "S"]
            # v1.10 early exit: protect the Strangle before any alignment or
            # 3:1 adjustment once 30% of the initial reference is reached.
            target = float(s.get("initial_strangle_max_profit", 0.0)) * STRANGLE_TAKE_PROFIT_FRACTION
            current = self.liquidation_net_pnl(ch)
            loss_stop = s.get("strangle_loss_stop")
            if loss_stop is None:
                credit_ref = float(s.get("strangle_initial_credit", s.get("initial_strangle_max_profit", 0.0)) or 0.0)
                loss_stop = -STRANGLE_MAX_LOSS_FRACTION * credit_ref if credit_ref > 0 else None
                s["strangle_loss_stop"] = loss_stop
            if loss_stop is not None and current <= float(loss_stop):
                self.log(f"STRANGLE MAX-LOSS EXIT · executable net {pnl_s(current)} <= stop {pnl_s(float(loss_stop))} · initial credit reference {pnl_s(float(s.get('strangle_initial_credit', s.get('initial_strangle_max_profit', 0.0)) or 0.0))}")
                self.close_all(f"Strangle max-loss stop ({pnl_s(current)} <= {pnl_s(float(loss_stop))}; {STRANGLE_MAX_LOSS_FRACTION:.0%} of initial credit reference)")
                return
            if target > 0 and current >= target:
                self.close_all(f"Strangle profit target reached ({pnl_s(current)} >= {pnl_s(target)})")
                return
            if len(shorts) == 2:
                if self.check_straddle(shorts, rows, ch):
                    return
                marks = sorted(ch[l["sym"]]["mark"] for l in shorts)
                if marks[0] > 0 and marks[1] / marks[0] >= RATIO_LIMIT and time.time() - self.last_adjust > 60:
                    self.adjust(shorts, rows, ch, marks[1] / marks[0])
                    shorts = [l for l in self.open_legs() if l["side"] == "S"]
                    self.check_straddle(shorts, rows, ch)  # the new leg may already be ~50 delta
        else:
            net_mark = self.net_pnl()
            net_exec = self.liquidation_net_pnl(ch)
            overall_target = float(s.get("overall_profit_target") or 0.0)
            if overall_target > 0 and net_exec >= overall_target and not s.get("protection_exit_latched", False):
                s["protection_exit_latched"] = True
                self.log(f"V1.10 OVERALL PROFIT TARGET EXIT · REST liquidation estimate {pnl_s(net_exec)} >= target {pnl_s(overall_target)}")
                self.close_all(f"v1.10 overall profit target reached ({pnl_s(net_exec)} >= {pnl_s(overall_target)}; 30% of initial reference)")
                return
            state = self.protection_state(net_exec, net_mark, ch)
            s.update(fly_net_peak=state["peak"], active_profit_floor=state["floor"],
                     protection_trigger=state["trigger"] or 0.0, protection_buffer=state["allowance"],
                     mark_net_pnl=net_mark, liquidation_net_pnl=net_exec)
            reason = None
            if not s.get("protection_exit_latched", False):
                if state["trigger"] is not None and net_exec <= state["trigger"]:
                    reason = "profit floor trigger"
                elif state["risk_stop"] is not None and net_exec <= state["risk_stop"]:
                    reason = "pre-arm risk stop"
            if not s.get("tp_armed", False) and net_exec >= float(s.get("tp", 0.0)):
                s["tp_armed"] = True
                s["fly_net_peak"] = max(state["peak"], net_exec)
                self.log(f"REST PROFIT ARM · liquidation net {pnl_s(net_exec)} reached arm {pnl_s(float(s.get('tp',0.0)))}")
            self._record_protection_trace("REST", "EXIT_TRIGGERED" if reason else ("ARMED" if s.get("tp_armed") else "CHECKED"), net_exec, state["floor"], state["trigger"], "FRESH", f"{reason or 'No exit'}; allowance={state['allowance']:.4f}; risk_stop={state['risk_stop']}")
            if reason:
                s["protection_exit_latched"] = True
                self.close_all(f"REST {reason} (net {pnl_s(net_exec)}; protected floor {pnl_s(state['floor'])}; trigger {pnl_s(state['trigger'] if state['trigger'] is not None else 0.0)}; allowance {pnl_s(state['allowance'])})")
                return
        self.save_state()

    def check_straddle(self, shorts, rows, ch):
        for l in shorts:
            if STRADDLE_MIN <= abs(ch[l["sym"]]["delta"]) <= STRADDLE_MAX:
                self.make_straddle(l, shorts, rows, ch)
                return True
        return False

    # ---- Rule 2: 3x rule adjustment
    def adjust(self, shorts, rows, ch, ratio):
        self.last_adjust = time.time()
        cheap = min(shorts, key=lambda l: ch[l["sym"]]["mark"])
        rich = max(shorts, key=lambda l: ch[l["sym"]]["mark"])
        target = ch[rich["sym"]]["mark"]
        pool = [r for r in rows if r["kind"] == cheap["kind"] and abs(r["delta"]) <= MAX_MATCH_DELTA
                and (r["strike"] < cheap["strike"] if cheap["kind"] == "C" else r["strike"] > cheap["strike"])]
        if not pool:
            return
        new = min(pool, key=lambda r: abs(r["bid"] - target))
        self.log(f"Premium Ratio {ratio:.1f} : 1 reached the {RATIO_LIMIT:.0f} : 1 limit - adjusting")
        self.close_leg(cheap, ch[cheap["sym"]], "3x Rule, Decayed strike")
        self.open_leg("S", new, "3x Rule : Premium matches the expensive strike")

    # ---- Rule 3: straddle, then iron fly hedge
    def make_straddle(self, anchor, shorts, rows, ch):
        """Convert only when the conservative projected conversion value preserves the floor."""
        K = anchor["strike"]
        other = next(l for l in shorts if l is not anchor)

        # Select the proposed wings before mutating positions or submitting any order.
        sum_prem = ch[anchor["sym"]]["mark"] + ch[other["sym"]]["mark"]
        calls = [r for r in rows if r["kind"] == "C"]
        puts = [r for r in rows if r["kind"] == "P"]
        if not calls or not puts:
            self.log("CONVERSION GATE BLOCKED · proposed call/put hedge contracts unavailable; keeping Strangle unchanged")
            return False
        hc = min(calls, key=lambda r: abs(r["strike"] - (K + sum_prem)))
        hp = min(puts, key=lambda r: abs(r["strike"] - (K - sum_prem)))

        # nps is the complete realized P&L from all legs closed during the Strangle
        # phase, including adjustments/replacements later associated with conversion.
        nps = sum(self.realized_leg_pnl(l) for l in self.s["legs"]
                  if l.get("phase_at_exit") == "strangle" or
                  (l.get("phase_at_exit") is None and l.get("exit") is not None
                   and not l.get("fly") and not l.get("straddle")))
        locked_floor = max(0.0, nps * STRANGLE_PROFIT_LOCK_FRACTION)

        # Existing open short legs are valued at executable ask-to-buy-back prices.
        # Estimate the immediate spread loss on the proposed long wings (buy at ask,
        # liquidation at bid). This is deliberately conservative and excludes fees,
        # market impact and any additional slippage, which can make actual results worse.
        current_liquidation = self.liquidation_net_pnl(ch)
        wing_spread_cost = 0.0
        for wing in (hc, hp):
            bid = float(wing.get("bid") or 0.0)
            ask = float(wing.get("ask") or 0.0)
            wing_spread_cost += max(0.0, ask - bid) * int(self.s.get("lots") or 0) * LOT_BTC
        projected_conversion = current_liquidation - wing_spread_cost
        gate_pass = conversion_gate_passes(projected_conversion, locked_floor)
        gate_audit = {
            "time_ist": stamp(), "decision": "ALLOW" if gate_pass else "BLOCK_AND_CLOSE",
            "strangle_realized_pnl": round(float(nps), 4),
            "protected_floor": round(float(locked_floor), 4),
            "current_liquidation_pnl": round(float(current_liquidation), 4),
            "estimated_wing_spread_cost": round(float(wing_spread_cost), 4),
            "projected_conversion_pnl": round(float(projected_conversion), 4),
            "call_wing": hc.get("sym"), "put_wing": hp.get("sym"),
            "floor_preserved": bool(gate_pass),
            "detail": "Projected liquidation estimate includes current executable close value and estimated long-wing spread cost; fees/slippage/market impact excluded."
        }
        self.s.setdefault("conversion_gate_audit", []).append(gate_audit)
        self.log(
            f"CONVERSION GATE · {gate_audit['decision']} · Strangle realized {pnl_s(nps)} · "
            f"protected floor {pnl_s(locked_floor)} · current liquidation {pnl_s(current_liquidation)} · "
            f"wing spread allowance {pnl_s(wing_spread_cost)} · projected conversion {pnl_s(projected_conversion)}"
        )
        self.save_state()
        if not gate_pass:
            reason = (f"Conversion gate failed: projected conversion P&L {pnl_s(projected_conversion)} "
                      f"below protected floor {pnl_s(locked_floor)}; closing Strangle instead of entering Iron Fly")
            self.log("CONVERSION GATE REJECTED · no Straddle replacement or Iron Fly hedge orders will be opened")
            self.close_all(reason)
            return False

        # Gate passed. Only now may the original conversion sequence mutate positions.
        if other["strike"] != K:
            row = next((r for r in rows if r["kind"] == other["kind"] and r["strike"] == K), None)
            if row is None:
                self.log(f"Straddle alignment skipped: no {other['kind']} contract at strike {K:.0f}")
                return False
            self.close_leg(other, ch[other["sym"]], "rolled to the non-ITM straddle strike")
            other = self.open_leg("S", row, "straddle leg")
            ch[row["sym"]] = row
        t = stamp()
        anchor["straddle"] = other["straddle"] = t
        self.s["straddle"] = t
        self.log(f"Straddle formed at {K:.0f}")
        for r in (hc, hp):
            self.open_leg("B", r, "iron fly hedge")["fly"] = t
        self.s["fly"] = t
        fly = self.open_legs()
        curve_x = np.linspace(K * 0.6, K * 1.4, 5000)
        curve = pnl_curve(fly, 0, curve_x)
        mp = max(0.0, float(curve.max()))
        ml = max(0.0, float(-curve.min()))
        crossings = np.where(np.diff(np.sign(curve)) != 0)[0]
        fly_be = [float(curve_x[i] - curve[i] * (curve_x[i+1] - curve_x[i]) / (curve[i+1] - curve[i]))
                  for i in crossings if curve[i+1] != curve[i]]
        locked_floor = max(0.0, nps * STRANGLE_PROFIT_LOCK_FRACTION)
        arm_level = nps + TP_FRACTION * mp
        self.s.update(phase="ironfly", nps=nps, fly_max_profit=mp, fly_max_loss=ml, fly_breakeven=fly_be,
                      sl=locked_floor, tp=arm_level, tp_armed=False, locked_strangle_floor=locked_floor,
                      active_profit_floor=locked_floor, fly_net_peak=nps, protection_exit_latched=False,
                      protection_trigger=locked_floor + PROTECTION_MIN_BUFFER_USD,
                      protection_buffer=PROTECTION_MIN_BUFFER_USD)
        conversion_net = self.liquidation_net_pnl(ch)
        conversion_audit = {"time_ist": stamp(), "phase": "STRANGLE_TO_IRON_FLY",
            "strangle_realized_pnl": round(float(nps), 4),
            "locked_floor": round(float(locked_floor), 4),
            "conversion_liquidation_pnl": round(float(conversion_net), 4),
            "floor_breached_at_conversion": bool(locked_floor > 0 and conversion_net < locked_floor),
            "profit_arm_level": round(float(arm_level), 4),
            "fly_max_profit": round(float(mp), 4), "fly_max_loss": round(float(ml), 4)}
        self.s.setdefault("phase_audit", []).append(conversion_audit)
        self.save_state()
        self.log(f"Iron fly formed at {K:.0f}; hedge strikes C {hc['strike']:.0f} / P {hp['strike']:.0f}; max profit {pnl_s(mp)}, max loss {pnl_s(-ml)}")
        self.log(f"Booked strangle profit {pnl_s(nps)}; protected floor {pnl_s(locked_floor)} (80% lock); "
                 f"profit-floor arm {pnl_s(arm_level)}; profit trigger disabled until positive floor/arm; pre-arm risk stop at 50% max-loss; trailing retention ladder 50/75/85/90%")
        self.save_state()
        return True

    # ---- closing
    def close_all(self, reason):
        if self.s.get("exit_state") == "EXITING" or self.s.get("phase") == "closed":
            self.log("CLOSE ALL SKIPPED · exit already in progress or strategy closed")
            return
        self.s["exit_state"] = "EXITING"
        self.log(f"CLOSE ALL INITIATED · reason: {reason}")
        self.log("EXIT SEQUENCE · snapshot market data and reconcile open legs")
        # Obtain a single fresh chain snapshot for the close sequence when possible.
        chain = {}
        try:
            chain = {r["sym"]: r for r in self.client.chain(self.s["expiry"])}
            self.last_chain = chain
            self.last_data_success = time.time()
            self.data_failures = 0
            self.data_health = "HEALTHY"
        except Exception as e:
            self.data_health, self.data_health_note = "CRITICAL", f"Close snapshot unavailable: {e}"
            self.log(f"CLOSE WARNING: fresh chain unavailable; fallback marks may be stale. {e}")
        # Compare the last fast-stream executable estimate with this fresh REST close snapshot.
        stream_estimate = self.s.get("liquidation_net_pnl")
        if chain and stream_estimate is not None:
            try:
                rest_estimate = self.liquidation_net_pnl(chain)
                gap = float(stream_estimate) - rest_estimate
                if abs(gap) >= 25.0:
                    self.log(f"PROTECTION GAP WARNING · last stream estimate {pnl_s(float(stream_estimate))}; fresh REST close estimate {pnl_s(rest_estimate)}; adverse estimate gap {pnl_s(gap)}. Execution may be worse and floor is not guaranteed.")
            except Exception as e:
                self.log(f"PROTECTION GAP CHECK UNAVAILABLE · {e}")
        # Close short legs first to reduce exposure, then protective long wings.
        ordered = sorted(self.open_legs(), key=lambda leg: 0 if leg["side"] == "S" else 1)
        for l in ordered:
            self.log(f"EXIT ACTION · {'SHORT' if l['side']=='S' else 'HEDGE'} leg {l['sym']} · closing remaining {int(l.get('lots',0)-l.get('closed_lots',0))} lots")
            row = chain.get(l["sym"])
            if row is None and self.feed:
                q=self.feed.fresh_quote(l["sym"], max_age=WS_QUOTE_MAX_AGE_SECONDS)
                if q:
                    row={"bid":q["bid"],"ask":q["ask"],"delta":float(l.get("delta_in") or 0)}
            if row is None:
                m = self.marks.get(l["sym"], l["entry"])
                if self.mode == "Live Trade":
                    self.s["exit_state"]="RECONCILIATION_REQUIRED"
                    self.log(f"LIVE EXIT BLOCKED · no fresh quote for {l['sym']}; refusing stale-mark close price. Manual exchange verification required.")
                    raise OrderError(f"{l['sym']}: no fresh REST or WebSocket quote for close")
                row = {"bid": m, "ask": m, "delta": 0.0}
                self.log(f"PAPER EXIT PRICE WARNING · fallback mark used for {l['sym']} because no fresh quote available")
            self.close_leg(l, row, reason)
        remaining = self.open_legs()
        if remaining:
            self.s["reconciliation_status"]="PARTIALLY_CLOSED"
            self.s["exit_state"]="RECONCILIATION_REQUIRED"
            self.log(f"CLOSE RECONCILIATION: {len(remaining)} strategy leg(s) remain open; trade is NOT marked closed.")
            self.save_state()
            return
        if self.mode == "Live Trade":
            try:
                symbols={l["sym"] for l in self.s.get("legs",[])}
                sizes=self._position_sizes_for_symbols(symbols)
                nonflat={k:v for k,v in sizes.items() if v!=0}
                active=[]
                for o in self._api_rows(self.client.active_orders()):
                    sym=str(o.get("product_symbol") or o.get("symbol") or "")
                    if sym in symbols: active.append(o)
                if nonflat or active:
                    self.s["reconciliation_status"]="RECONCILIATION_REQUIRED"
                    self.s["exit_state"]="RECONCILIATION_REQUIRED"
                    self.log(f"EXCHANGE FLAT CHECK FAILED · positions={nonflat} · active_orders={len(active)}. Trade remains unresolved.")
                    self.save_state()
                    return
            except Exception as exc:
                self.s["reconciliation_status"]="POSITION_STATUS_UNKNOWN"
                self.s["exit_state"]="RECONCILIATION_REQUIRED"
                self.log(f"EXCHANGE POSITION VERIFICATION FAILED · {exc}. Cannot mark Live trade closed.")
                self.save_state()
                return
        self.s["reconciliation_status"]="POSITION_FLAT_CONFIRMED"
        self.s["exit_state"]="POSITION_FLAT_CONFIRMED"
        self.log("POSITION FLAT CONFIRMED · strategy ledger and exchange positions are flat; no relevant active orders")
        self._finish(reason)

    def _append_trade_to_excel(self):
        """Append completed trade to a persistent workbook; ledger columns mirror Position Ledger."""
        if self.s.get("excel_archived"):
            return
        from openpyxl import Workbook, load_workbook
        from openpyxl.styles import Font, PatternFill, Border, Side
        path = self.trade_xlsx
        if os.path.exists(path):
            wb = load_workbook(path)
        else:
            wb = Workbook()
            ws0 = wb.active
            ws0.title = "Position Ledger"
            ws0.append(COLUMNS)
            logs = wb.create_sheet("Execution Activity")
            logs.append(["Trade Heading", "Activity Entry"])
        ws = wb["Position Ledger"]
        if ws.max_row == 1 and ws.cell(1,1).value is None:
            ws.append(COLUMNS)
        heading = self.s.get("trade_heading") or f"TRADE SET · {stamp()} · {self.mode} · Expiry {self.s.get('expiry')} · {self.s.get('lots')} lots"
        # Heading row is a visual separator between strategy sets.
        ws.append([heading] + [None]*(len(COLUMNS)-1))
        rows = self.table().to_dict("records")
        for row in rows:
            if row.get("Date") == "Total":
                continue
            ws.append([row.get(col, "") for col in COLUMNS])
        final_row = {c: "" for c in COLUMNS}
        final_row["Date"] = "FINAL PROFIT"
        final_row["Realised P&L"] = pnl_s(float(self.s.get("final") or 0.0))
        ws.append([final_row.get(col, "") for col in COLUMNS])
        # Add one activity line per row, with the trade heading as a separate field.
        logs_ws = wb["Execution Activity"] if "Execution Activity" in wb.sheetnames else wb.create_sheet("Execution Activity")
        for group in self.sets:
            if group.get("heading") == heading:
                for line in reversed(group.get("lines", [])):
                    logs_ws.append([heading, line])
                break
        # Format headings and final profit rows.
        for row in ws.iter_rows():
            if row[0].value and str(row[0].value).startswith("TRADE SET"):
                for cell in row:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill("solid", fgColor="17365D")
        for row in ws.iter_rows():
            if row[0].value == "FINAL PROFIT":
                for cell in row:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill("solid", fgColor="287A47")
        for sheet in wb.worksheets:
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for col_cells in sheet.columns:
                max_len = min(45, max(10, max((len(str(c.value or "")) for c in col_cells), default=10)+2))
                sheet.column_dimensions[col_cells[0].column_letter].width = max_len
        # Append one diagnostics row per run for traceability; never overwrite prior run rows.
        diag_ws = wb["Run Diagnostics"] if "Run Diagnostics" in wb.sheetnames else wb.create_sheet("Run Diagnostics")
        if diag_ws.max_row == 1 and diag_ws.cell(1,1).value is None:
            diag_ws.delete_rows(1, 1)
            diag_ws.append(["Run ID", "Bot Release", "Mode", "Expiry", "Lots", "Start Time (IST)", "Close Time (IST)", "Exit Reason", "Final Realized P&L", "Fallback Quote Used", "Market Data Warning Logged", "Exit Data Health", "Exit Data Age (s)", "Exit Data Failure Count"])
        activity_lines = [line for group in self.sets if group.get("heading") == heading for line in group.get("lines", [])]
        fallback_used = any("fallback mark used" in line.lower() for line in activity_lines)
        market_warning = any(("MARKET DATA" in line.upper() or "CLOSE WARNING" in line.upper() or "PAPER EXIT PRICE WARNING" in line.upper()) for line in activity_lines)
        exit_health, exit_age, exit_failures = self.data_health_snapshot()
        diag_ws.append([self.s.get("trade_run_id") or heading, BOT_RELEASE, self.mode, self.s.get("expiry", ""), self.s.get("lots", ""), self.s.get("trade_started_at", ""), now_ist().strftime("%Y-%m-%d %H:%M:%S IST"), self.s.get("exit_reason", ""), pnl_s(float(self.s.get("final") or 0.0)), "YES" if fallback_used else "NO", "YES" if market_warning else "NO", exit_health, round(exit_age, 2) if exit_age < 999999 else "N/A", exit_failures])
        diag_ws.freeze_panes = "A2"
        diag_ws.auto_filter.ref = diag_ws.dimensions
        trace_ws = wb["Protection Trace"] if "Protection Trace" in wb.sheetnames else wb.create_sheet("Protection Trace")
        if trace_ws.max_row == 1 and trace_ws.cell(1,1).value is None:
            trace_ws.delete_rows(1,1)
            trace_ws.append(["Run ID","Timestamp (IST)","Source","Decision","Liquidation P&L","Protected Floor","Trigger","Quote Health","Detail"])
        for tr in self.s.get("protection_trace",[]):
            trace_ws.append([self.s.get("trade_run_id") or heading,tr.get("time_ist"),tr.get("source"),tr.get("decision"),tr.get("liquidation_pnl"),tr.get("protected_floor"),tr.get("trigger"),tr.get("quote_health"),tr.get("detail")])
        trace_ws.freeze_panes="A2"
        trace_ws.auto_filter.ref=trace_ws.dimensions
        phase_ws = wb["Phase P&L Audit"] if "Phase P&L Audit" in wb.sheetnames else wb.create_sheet("Phase P&L Audit")
        if phase_ws.max_row == 1 and phase_ws.cell(1,1).value is None:
            phase_ws.delete_rows(1,1)
            phase_ws.append(["Run ID", "Timestamp (IST)", "Transition", "Strangle Realized P&L", "80% Protected Floor", "Conversion Liquidation P&L", "Floor Breached At Conversion", "Iron Fly Profit Arm", "Iron Fly Max Profit", "Iron Fly Max Loss"])
        for audit in self.s.get("phase_audit", []):
            phase_ws.append([self.s.get("trade_run_id") or heading, audit.get("time_ist"), audit.get("phase"), audit.get("strangle_realized_pnl"), audit.get("locked_floor"), audit.get("conversion_liquidation_pnl"), "YES" if audit.get("floor_breached_at_conversion") else "NO", audit.get("profit_arm_level"), audit.get("fly_max_profit"), audit.get("fly_max_loss")])
        phase_ws.freeze_panes="A2"
        phase_ws.auto_filter.ref=phase_ws.dimensions
        gate_ws = wb["Conversion Gate Audit"] if "Conversion Gate Audit" in wb.sheetnames else wb.create_sheet("Conversion Gate Audit")
        if gate_ws.max_row == 1 and gate_ws.cell(1,1).value is None:
            gate_ws.delete_rows(1,1)
            gate_ws.append(["Run ID", "Timestamp (IST)", "Decision", "Strangle Realized P&L", "Protected Floor", "Current Liquidation P&L", "Estimated Wing Spread Cost", "Projected Conversion P&L", "Call Wing", "Put Wing", "Floor Preserved", "Detail"])
        for audit in self.s.get("conversion_gate_audit", []):
            gate_ws.append([self.s.get("trade_run_id") or heading, audit.get("time_ist"), audit.get("decision"), audit.get("strangle_realized_pnl"), audit.get("protected_floor"), audit.get("current_liquidation_pnl"), audit.get("estimated_wing_spread_cost"), audit.get("projected_conversion_pnl"), audit.get("call_wing"), audit.get("put_wing"), "YES" if audit.get("floor_preserved") else "NO", audit.get("detail")])
        gate_ws.freeze_panes = "A2"
        gate_ws.auto_filter.ref = gate_ws.dimensions
        fee_ws = wb["Exchange Fee Audit"] if "Exchange Fee Audit" in wb.sheetnames else wb.create_sheet("Exchange Fee Audit")
        if fee_ws.max_row == 1 and fee_ws.cell(1,1).value is None:
            fee_ws.delete_rows(1,1)
            fee_ws.append(["Run ID", "Contract", "Entry Order ID", "Entry Fill Price", "Entry Commission", "Exit Order ID", "Exit Fill Price", "Exit Commission", "Gross Leg P&L", "Net Leg P&L After Known Fees", "Fee Coverage"])
        for leg in self.s.get("legs", []):
            entry_fee, exit_fee = leg.get("entry_commission"), leg.get("exit_commission")
            gross_leg = self.leg_pnl(leg)
            fee_complete = entry_fee is not None and exit_fee is not None
            net_leg = gross_leg - float(entry_fee or 0) - float(exit_fee or 0) if fee_complete else None
            fee_ws.append([self.s.get("trade_run_id") or heading, leg.get("sym"), leg.get("entry_order_id"),
                           leg.get("entry"), entry_fee, leg.get("exit_order_id"), leg.get("exit"), exit_fee,
                           round(gross_leg, 8), round(net_leg, 8) if net_leg is not None else None,
                           "COMPLETE" if fee_complete else "INCOMPLETE / LEGACY OR API FIELD MISSING"])
        fee_ws.freeze_panes = "A2"
        fee_ws.auto_filter.ref = fee_ws.dimensions
        for cell in diag_ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="17365D")
        # Configuration snapshot for auditability; informational only, not strategy inputs.
        config_ws = wb["Configuration Snapshot"] if "Configuration Snapshot" in wb.sheetnames else wb.create_sheet("Configuration Snapshot")
        if config_ws.max_row == 1 and config_ws.cell(1,1).value is None:
            config_ws.delete_rows(1, 1)
            config_ws.append(["Configuration / Runtime Parameter", "Value", "Purpose / Context"])
        elif config_ws.max_row == 0:
            config_ws.append(["Configuration / Runtime Parameter", "Value", "Purpose / Context"])
        config_ws.append([f"CONFIGURATION SNAPSHOT · {self.s.get('trade_run_id') or heading}", None, None])
        snapshot = [
            ("Bot Release", BOT_RELEASE, "Exact source release"),
            ("Run ID", self.s.get("trade_run_id") or heading, "Unique trade set traceability"),
            ("Trade Start", self.s.get("trade_started_at", ""), "Trade start timestamp IST"),
            ("Trade Close", now_ist().strftime("%Y-%m-%d %H:%M:%S IST"), "Archive timestamp IST"),
            ("Exit Reason", self.s.get("exit_reason", ""), "Completion reason"),
            ("Final Realized P&L", pnl_s(float(self.s.get("final") or 0.0)), "Final closed-trade P&L"),
            ("Mode", self.mode, "Paper simulation / Live production"),
            ("Expiry", self.s.get("expiry", ""), "Trade configuration"),
            ("Lots", self.s.get("lots", ""), "Trade configuration"),
            ("LOT_BTC", LOT_BTC, "Contract size constant"),
            ("RATIO_LIMIT", RATIO_LIMIT, "Premium ratio adjustment"),
            ("STRANGLE_TAKE_PROFIT_FRACTION", STRANGLE_TAKE_PROFIT_FRACTION, "Initial-reference target"),
            ("STRANGLE_MAX_LOSS_FRACTION", STRANGLE_MAX_LOSS_FRACTION, "Strangle risk-stop reference"),
            ("STRANGLE_PROFIT_LOCK_FRACTION", STRANGLE_PROFIT_LOCK_FRACTION, "Booked profit lock"),
            ("FLY_TRAIL_FRACTION", FLY_TRAIL_FRACTION, "Iron Fly trail"),
            ("PROTECTION_MIN_BUFFER_USD", PROTECTION_MIN_BUFFER_USD, "Protection allowance"),
            ("PROTECTION_SPREAD_MULTIPLIER", PROTECTION_SPREAD_MULTIPLIER, "Protection allowance"),
            ("PROTECTION_MAX_BUFFER_USD", PROTECTION_MAX_BUFFER_USD, "Protection allowance cap"),
            ("PROTECTION_RISK_STOP_FRACTION", PROTECTION_RISK_STOP_FRACTION, "Pre-arm risk stop"),
            ("LIVE_MAX_LOTS", LIVE_MAX_LOTS, "Software cap, not safe-size guidance"),
            ("LIVE_TRADING_ENABLED", LIVE_TRADING_ENABLED, "Hard lock for Live opening/automated orders"),
            ("REQUEST_TIMEOUT", str(REQUEST_TIMEOUT), "Connect/read timeout"),
            ("POLL_SECONDS", POLL_SECONDS, "REST monitoring cadence"),
            ("FAST_PROTECTION_SECONDS", FAST_PROTECTION_SECONDS, "Cached WS check cadence"),
            ("WS_QUOTE_MAX_AGE_SECONDS", WS_QUOTE_MAX_AGE_SECONDS, "Quote freshness threshold"),
            ("REST_FAILURE_BACKOFF", str(REST_FAILURE_BACKOFF), "Retry backoff"),
        ]
        for item in snapshot:
            config_ws.append(list(item))
        config_ws.freeze_panes = "A2"
        config_ws.auto_filter.ref = config_ws.dimensions
        for cell in config_ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="17365D")
        for row in config_ws.iter_rows():
            if row[0].value and str(row[0].value).startswith("CONFIGURATION SNAPSHOT"):
                for cell in row:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill("solid", fgColor="365F91")
        for sheet in (diag_ws, config_ws):
            for col_cells in sheet.columns:
                max_len = min(55, max(12, max((len(str(c.value or "")) for c in col_cells), default=12) + 2))
                sheet.column_dimensions[col_cells[0].column_letter].width = max_len
        wb.save(path)
        self.s["excel_archived"] = True
        self.log(f"EXCEL ARCHIVE UPDATED · {path} · final profit {pnl_s(float(self.s.get('final') or 0.0))}")

    def _finish(self, reason):
        self.s["final"] = sum(self.leg_pnl(l) for l in self.s["legs"])
        fee_summary = self.exchange_fee_summary()
        if fee_summary and fee_summary["complete"]:
            self.s["exchange_fees_total"] = round(float(fee_summary["fees"]), 8)
            self.s["exchange_net_realized_pnl"] = round(float(self.s["final"]) - float(fee_summary["fees"]), 8)
        else:
            self.s["exchange_fees_total"] = None
            self.s["exchange_net_realized_pnl"] = None
        self.s["exit_reason"] = str(reason)
        self.s["trade_closed_at"] = now_ist().strftime("%Y-%m-%d %H:%M:%S IST")
        self.s["completed_phase"] = self.s.get("phase", "")
        self.s["phase"] = "closed"
        self.s["exit_state"] = "POSITION_FLAT_CONFIRMED"
        self.log(f"CLOSED ALL ({reason}). Gross realised P&L {pnl_s(self.s['final'])}")
        if self.s.get("exchange_net_realized_pnl") is not None:
            self.log(f"EXCHANGE FEE RECONCILIATION · fees {pnl_s(-float(self.s['exchange_fees_total']))} · net realised P&L {pnl_s(float(self.s['exchange_net_realized_pnl']))}")
        elif self.mode == "Live Trade":
            self.log("EXCHANGE FEE RECONCILIATION INCOMPLETE · one or more entry/exit commissions are unavailable; gross P&L is not represented as net P&L.")
        self.save_state()
        try:
            self._append_trade_to_excel()
        except Exception as e:
            self.log(f"EXCEL ARCHIVE ERROR · trade closed but workbook update failed: {e}")
        self.save_state()
        self.stop.set()
        if self.feed:
            self.feed.stop()

    def settle(self):
        spot = self.client.spot()
        for l in self.open_legs():
            l.update(exit=float(intrinsic(l["kind"], l["strike"], spot)), t_out=stamp(), delta_out=None)
        self._finish("expiry")

    def manual_close(self, reason="Manual close all confirmed"):  # Stop Bot / Close All -> Yes
        self.stop.set()
        if self.th and self.th.is_alive():
            self.th.join(timeout=15)
            if self.th.is_alive():
                return "The strategy worker has not stopped yet. Please wait and retry; no closing orders were sent."
        if self.mode == "Live Trade":
            if not self.client:
                return "Cannot verify or close Live positions: authenticate the Live account first."
            snapshot = self.refresh_exchange_snapshot(force=True)
            if not snapshot:
                return f"Live close blocked: exchange state unavailable ({self.exchange_snapshot_error or 'unknown error'}). Verify the account directly."
            expected = {x["sym"]: (int(x.get("lots",0))-int(x.get("closed_lots",0))) * (-1 if x.get("side")=="S" else 1)
                        for x in self.open_legs()}
            actual = {str(x.get("product_symbol") or x.get("symbol") or ""): int(float(x.get("size") or 0))
                      for x in snapshot.get("positions", []) if int(float(x.get("size") or 0)) != 0}
            if snapshot.get("position_identity_unknown") or snapshot.get("active_orders") or actual != expected:
                self.s.update(reconciliation_status="RECONCILIATION_REQUIRED", exit_state="RECONCILIATION_REQUIRED")
                self.save_state()
                self.log(f"MANUAL LIVE CLOSE BLOCKED · bot expected {expected} · exchange actual {actual} · active BTC orders {len(snapshot.get('active_orders', []))}. Resolve mismatch directly before sending any close order.")
                return "Manual Live close blocked because bot state and exchange positions/orders do not match. No closing order was sent; reconcile directly with Delta Exchange first."
        if self.open_legs():
            if not self.client:
                self.log("CLOSE REQUEST NOT EXECUTED: no exchange/public-data connection is active.")
                return "Cannot close positions: connect the selected trading mode first."
            try:
                self.close_all(reason)
            except OrderError as e:
                self.save_state()
                self.log(f"CLOSE NOT FULLY CONFIRMED: {e}. Verify/cancel orders and reconcile positions on Delta Exchange.")
                return f"Close not fully confirmed: {e}. Verify open orders and positions directly on the exchange."
        else:
            self.s["final"] = sum(self.leg_pnl(l) for l in self.s.get("legs", []))
            if self.s.get("phase") not in ("idle", "closed"):
                self.s["phase"] = "closed"
            self.log(f"BOT STOPPED ({reason}). Final booked P&L {pnl_s(self.s['final'] or 0.0)}")
            self.save_state()
        if self.feed and not self.open_legs():
            self.feed.stop()
        # Keep closed trade rows and final P&L visible. A subsequent Start Bot
        # starts a fresh state; do not delete the completed strategy record.
        self.save_state()
        return None

    # ---- screen data
    def table(self):
        rows, unreal, booked = [], 0.0, 0.0
        for l in self.s["legs"]:
            p, closed = self.leg_pnl(l), l["exit"] is not None
            if not closed:
                unreal += p
            elif l["side"] == "S":
                booked += p
            q = l["lots"] * LOT_BTC
            rows.append({"Date": l["t_in"], "Contract": f"{l['side']} {l['kind']}-{l['strike']:.0f}", "Lot": l["lots"],
                         "Delta In": f"{l['delta_in']:.2f}", "Entry Price": money(l["entry"] * q),
                         "Delta Out": "-" if l["delta_out"] is None else f"{l['delta_out']:.2f}",
                         "Exit Price": money(l["exit"] * q) if closed else "-",
                         "Unrealised P&L": "-" if closed else pnl_s(p), "Realised P&L": pnl_s(p) if closed else "-",
                         "Booked Profit": pnl_s(p) if closed and l["side"] == "S" else "-",
                         "Straddle": f"YES {l['straddle'][-8:]}" if l["straddle"] else "NO",
                         "Iron Fly": f"YES {l['fly'][-8:]}" if l["fly"] else "NO"})
        if rows:
            rows.append({c: "" for c in COLUMNS} | {"Date": "Total", "Unrealised P&L": pnl_s(unreal),
                         "Realised P&L": pnl_s(self.s["final"]) if self.s["final"] is not None else "-",
                         "Booked Profit": pnl_s(booked)})
        return pd.DataFrame(rows, columns=COLUMNS)

    def ratio(self):
        sh = [self.marks.get(l["sym"], 0) for l in self.open_legs() if l["side"] == "S"]
        return max(sh) / min(sh) if len(sh) == 2 and min(sh) > 0 else None

    @staticmethod
    def realized_leg_pnl(leg):
        """Realized P&L only, including partial fills; independent of later UI tags."""
        closed = int(leg.get("closed_lots", 0) or (leg.get("lots", 0) if leg.get("exit") is not None else 0))
        if closed <= 0:
            return 0.0
        exit_px = leg.get("exit") if leg.get("exit") is not None else leg.get("partial_exit_price")
        if exit_px is None:
            return 0.0
        direction = -1 if leg.get("side") == "S" else 1
        return (float(exit_px) - float(leg["entry"])) * direction * closed * LOT_BTC

    def booked_strangle_profit(self):
        """Net realized P&L of every leg closed before Iron Fly conversion.

        Do not filter by final straddle/fly label: an adjustment leg can be reclassified
        during conversion, but its realized gain/loss remains part of the Strangle phase.
        """
        legs = self.s.get("legs", [])
        if self.s.get("fly"):
            return sum(self.realized_leg_pnl(l) for l in legs
                       if l.get("phase_at_exit") == "strangle" or
                       (l.get("phase_at_exit") is None and l.get("exit") is not None and not l.get("fly") and not l.get("straddle")))
        return sum(self.realized_leg_pnl(l) for l in legs if l.get("exit") is not None)

    def analysis(self):
        s, open_ = self.s, self.open_legs()
        if not open_:
            return None
        booked = sum(self.leg_pnl(l) for l in s["legs"] if l["exit"] is not None)
        ks = [l["strike"] for l in open_] + [self.spot or open_[0]["strike"]]
        xs = np.linspace(min(ks) * 0.9, max(ks) * 1.1, 600)
        c = pnl_curve(open_, booked, xs)
        calls_net_short = sum((1 if l["side"] == "S" else -1) * l["lots"] for l in open_ if l["kind"] == "C") > 0
        idx = np.where(np.diff(np.sign(c)) != 0)[0]
        roots = [xs[i] - c[i] * (xs[i + 1] - xs[i]) / (c[i + 1] - c[i]) for i in idx]
        return dict(xs=xs, c=c, max_profit=float(c.max()), max_loss=None if calls_net_short else float(c.min()),
                    be=(roots[0], roots[-1]) if roots else None)

    def excel_bytes(self):
        """Download the same persistent trade workbook; create an initial workbook if absent."""
        if os.path.exists(self.trade_xlsx):
            with open(self.trade_xlsx, "rb") as f:
                return f.read()
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Position Ledger"
        ws.append(COLUMNS)
        logs = wb.create_sheet("Execution Activity")
        logs.append(["Trade Heading", "Activity Entry"])
        for group in self.sets:
            for line in reversed(group.get("lines", [])):
                logs.append([group.get("heading", ""), line])
        buf = io.BytesIO()
        wb.save(buf)
        return buf.getvalue()


# ================================================================== REDESIGNED STREAMLIT UI

# Engine v1.6.1 fixes closed-screen refresh and Execution Activity newline rendering; engine rules unchanged.
# UI presentation follows the terminal layout and closed-trade reset requirements.

THEME = """<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:Inter,sans-serif}
.stApp{background:#070d18;color:#e7edf7}
[data-testid="stHeader"]{background:rgba(7,13,24,.94)}
.block-container{max-width:1750px;padding-top:1rem;padding-bottom:2rem}
h1,h2,h3,h4{color:#f6f9ff!important;letter-spacing:-.025em}
p,label,[data-testid="stWidgetLabel"] p,.stMarkdown{color:#d4deed}
label,[data-testid="stWidgetLabel"] p{font-size:14px!important}
.metric-icon{font-size:19px;margin-right:6px}
.value-positive{color:#35d399!important}.value-negative{color:#fb7185!important}.value-neutral{color:#e6edf7!important}
.metric-card{background:linear-gradient(145deg,#14243a,#0d1727);border:1px solid #253953;border-radius:14px;padding:14px 16px;min-height:96px;box-shadow:0 4px 18px #0002}
.metric-card .metric-label{color:#9eafc7;font-size:13px;margin-bottom:9px}
.metric-card .metric-value{font-size:22px;font-weight:780;letter-spacing:-.025em}
div[data-testid="stMetric"]{background:linear-gradient(145deg,#14243a,#0d1727);border:1px solid #253953;padding:13px 15px;border-radius:14px}
div[data-testid="stMetricLabel"]{color:#9eafc7;font-size:.82rem}
div[data-testid="stMetricValue"]{color:#f3f7ff;font-size:1.4rem}
div[data-testid="stTabs"] button{color:#9eafc7;font-weight:650;padding:12px 16px}
div[data-testid="stTabs"] button[aria-selected="true"]{color:#60a5fa;border-bottom-color:#3b82f6}
.stButton button,.stDownloadButton button{border-radius:10px;font-weight:700;font-size:14px;min-height:2.55rem}
div[data-testid="stDataFrame"]{border:1px solid #253953;border-radius:11px;overflow:hidden}
.pill{display:inline-block;border-radius:999px;padding:5px 11px;font-size:.74rem;font-weight:750;letter-spacing:.03em}
.pill-green{background:#103b31;color:#45d6a0;border:1px solid #17694f}
.pill-amber{background:#3a2b12;color:#f6c76b;border:1px solid #73521e}
.pill-red{background:#421e28;color:#ff8794;border:1px solid #783342}
.panel-card{background:linear-gradient(145deg,#111e30,#0d1727);border:1px solid #263b57;border-radius:15px;padding:14px 16px}
.panel-heading{font-size:1rem;font-weight:750;color:#f0f5fd;margin-bottom:8px}
.subtle{color:#91a3bc;font-size:.82rem}
.strategy-banner{display:flex;align-items:center;gap:14px;padding:15px 18px;margin:8px 0 16px;border:1px solid #24466d;border-radius:14px;background:linear-gradient(110deg,#102744,#101d30 65%,#102b35)}
.strategy-icon{font-size:1.8rem;background:#173b61;padding:9px 12px;border-radius:12px}
.strategy-kicker{font-weight:800;letter-spacing:.07em;color:#eaf4ff;font-size:1rem}
.strategy-sub{font-size:.78rem;color:#9eb3ce;margin-top:3px}
.state-pill{margin-left:auto;background:#123b32;color:#5ee3b0;border:1px solid #1b765c;padding:6px 11px;border-radius:99px;font-size:.72rem;font-weight:800}
.profit-footer{display:flex;justify-content:space-between;align-items:center;background:linear-gradient(90deg,#102c2b,#12233a);border:1px solid #1d6954;border-radius:10px;padding:12px 14px;margin-top:8px;color:#a9c8c2;font-size:.74rem;font-weight:700}
.profit-footer strong{font-size:1.1rem}
.empty-chart{height:310px;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;color:#9eb3ce;background:linear-gradient(145deg,#101d30,#0d1a2c);border-radius:10px}
.empty-chart b{color:#e6edf7;margin-top:10px}.empty-chart p{font-size:.8rem;max-width:260px;color:#91a3bc}
div[data-testid="stAlert"]{border-radius:11px}
hr{border-color:#253953}
/* v1.12 dashboard redesign — presentation-only overrides */
.stApp{background:radial-gradient(ellipse at 12% 0%,#14243b 0%,#09111e 38%,#070d18 76%);}
.block-container{max-width:1680px;padding-top:1.35rem;padding-left:clamp(1rem,2.5vw,2.6rem);padding-right:clamp(1rem,2.5vw,2.6rem)}
[data-testid="stTabs"]{background:rgba(12,22,36,.78);border:1px solid #223650;border-radius:15px;padding:5px 8px;margin:12px 0 16px}
[data-testid="stTabs"] button{border-radius:10px!important;padding:10px 14px!important;transition:all .18s ease}
[data-testid="stTabs"] button[aria-selected="true"]{background:#173455;color:#e8f3ff!important;border-bottom:0!important;box-shadow:inset 0 0 0 1px #2e5d8a}
.metric-card{background:linear-gradient(145deg,rgba(23,39,61,.96),rgba(11,21,35,.98));border-color:#2b405c;border-radius:16px;padding:15px 17px;min-height:104px;box-shadow:0 7px 24px rgba(0,0,0,.15)}
.metric-card .metric-label{display:flex;align-items:center;color:#a8bad2;font-size:.79rem;font-weight:650;letter-spacing:.025em}
.metric-card .metric-value{font-size:clamp(1.05rem,1.6vw,1.45rem);line-height:1.25;margin-top:2px;overflow-wrap:anywhere}
div[data-testid="stMetric"]{border-radius:15px;background:linear-gradient(145deg,#17283f,#0c1727);border-color:#2a405d;box-shadow:0 6px 20px rgba(0,0,0,.12)}
.strategy-banner{border-radius:16px;padding:16px 18px;background:linear-gradient(110deg,#142d49,#101c2e 62%,#102a31);border-color:#2c4e73;box-shadow:0 5px 20px rgba(0,0,0,.12)}
.state-pill{white-space:nowrap}
.panel-card{border-radius:16px}
.stButton button,.stDownloadButton button{border-radius:11px;transition:transform .12s ease,filter .12s ease}
.stButton button:hover,.stDownloadButton button:hover{filter:brightness(1.08);transform:translateY(-1px)}
[data-testid="stDataFrame"],[data-testid="stTable"]{border-radius:13px}
[data-testid="stAlert"]{border:1px solid rgba(120,150,190,.2);box-shadow:0 3px 15px rgba(0,0,0,.08)}
/* Compact stacking on phone-width displays; no strategy or state logic changes. */
@media (max-width:900px){.block-container{padding-top:.8rem;padding-left:.8rem;padding-right:.8rem}.metric-card{padding:12px;min-height:88px}.metric-card .metric-value{font-size:1.05rem}.strategy-banner{padding:12px;gap:8px}.strategy-kicker{font-size:.88rem}.strategy-sub{font-size:.72rem}.state-pill{font-size:.65rem;padding:5px 8px}[data-testid="stTabs"]{overflow-x:auto}[data-testid="stTabs"] button{padding:8px 9px!important;font-size:.78rem}}
@media (max-width:520px){.block-container{padding-left:.55rem;padding-right:.55rem}.metric-card .metric-label{font-size:.7rem}.metric-card .metric-value{font-size:.95rem}.strategy-icon{font-size:1.3rem;padding:7px}.state-pill{margin-left:0}.stButton button,.stDownloadButton button{min-height:2.35rem;font-size:.78rem}}
/* v1.12 cockpit polish: presentation-only */
.brand-header{display:flex;align-items:center;gap:14px;padding:15px 18px;border:1px solid #263f5e;border-radius:18px;background:linear-gradient(110deg,rgba(19,39,65,.98),rgba(12,22,37,.98));box-shadow:0 8px 28px rgba(0,0,0,.18)}
.brand-mark{width:44px;height:44px;display:flex;align-items:center;justify-content:center;border-radius:13px;background:linear-gradient(145deg,#2563eb,#0f3c70);font-size:1.3rem;font-weight:900;color:white;box-shadow:0 4px 16px #2563eb33}
.brand-name{font-size:1.18rem;font-weight:850;letter-spacing:.08em;color:#f3f8ff}.brand-sub{font-size:.72rem;color:#9fb5d1;letter-spacing:.06em;margin-top:3px}
.header-right{margin-left:auto;text-align:right}.header-time{color:#a9bdd7;font-size:.78rem;margin-top:7px}
.overview-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:12px 0 4px}
.overview-tile{border:1px solid #263b56;background:linear-gradient(145deg,#14253b,#0b1728);border-radius:13px;padding:11px 14px}
.overview-label{font-size:.7rem;color:#91a8c5;text-transform:uppercase;letter-spacing:.08em}.overview-value{font-size:1rem;font-weight:800;color:#edf5ff;margin-top:5px}
@media(max-width:700px){.brand-header{align-items:flex-start;padding:12px}.brand-mark{width:36px;height:36px}.brand-name{font-size:1rem}.brand-sub{font-size:.62rem}.header-right{font-size:.7rem}.overview-strip{grid-template-columns:repeat(2,minmax(0,1fr))}}

/* v2.0.1 UI polish: consistent rhythm, readable closed-state, and button alignment */
.block-container{padding-bottom:2rem}
[data-testid="stVerticalBlock"]{gap:.72rem}
[data-testid="stHorizontalBlock"]{gap:clamp(.55rem,1.15vw,1rem)}
[data-testid="stMarkdownContainer"] p{line-height:1.48;margin-bottom:.38rem}
[data-testid="stMarkdownContainer"] h3,[data-testid="stMarkdownContainer"] h4{line-height:1.25;margin-top:.45rem;margin-bottom:.45rem}
.closed-summary{padding:16px 18px;border:1px solid #285276;border-radius:15px;background:linear-gradient(110deg,#142c47,#102032 65%,#10302f);margin:8px 0 12px}
.closed-summary-title{font-weight:850;letter-spacing:.045em;color:#e8f3ff;font-size:1rem;line-height:1.35}
.closed-summary-sub{color:#a9bdd6;font-size:.82rem;line-height:1.5;margin-top:6px}
.closed-summary-pnl{font-size:1.55rem;font-weight:850;margin-top:10px;line-height:1.25}
.closed-summary-result{font-size:.72rem;vertical-align:middle;padding:4px 8px;border-radius:99px;background:#173347;color:#c5d7e9;letter-spacing:.04em}
.control-button-offset{height:27px}
.stButton button,.stDownloadButton button{padding-left:1rem!important;padding-right:1rem!important}
@media(max-width:760px){.closed-summary{padding:12px}.closed-summary-title{font-size:.88rem}.closed-summary-sub{font-size:.75rem}.closed-summary-pnl{font-size:1.25rem}.control-button-offset{height:0}}
</style>"""


def value_class(value):
    try:
        return "value-negative" if float(value) < 0 else "value-positive" if float(value) > 0 else "value-neutral"
    except (TypeError, ValueError):
        return "value-neutral"


def metric_card(label, value, icon=""):
    cls = value_class(value) if isinstance(value, (int, float)) else (
        "value-negative" if isinstance(value, str) and value.strip().startswith("-$") else
        "value-positive" if isinstance(value, str) and value.strip().startswith(("+$", "$")) else
        "value-neutral")
    st.markdown(
        f"<div class='metric-card'><div class='metric-label'><span class='metric-icon'>{icon}</span>{label}</div>"
        f"<div class='metric-value {cls}'>{value}</div></div>", unsafe_allow_html=True)


def color_money_table(df):
    def color_cell(v):
        if isinstance(v, str) and "$" in v:
            return "color: #fb7185; font-weight:600" if v.strip().startswith("-") else "color: #35d399; font-weight:600"
        return ""
    return df.style.applymap(color_cell)


def levels_bar(net, sl, tp):
    lo, hi = min(sl, net) - .25 * max(tp-sl, .01), max(tp, net) + .25 * max(tp-sl, .01)
    def pos(v): return max(0, min(100, (v-lo)/(hi-lo)*100))
    st.markdown(
        f"<div style='position:relative;height:9px;background:#334155;border-radius:8px;margin:13px 0 27px'>"
        f"<div style='position:absolute;left:0;width:{pos(net):.1f}%;height:9px;background:#3b82f6;border-radius:8px'></div>"
        f"<div style='position:absolute;left:{pos(sl):.1f}%;top:-4px;width:3px;height:17px;background:#ef4444'></div>"
        f"<div style='position:absolute;left:{pos(tp):.1f}%;top:-4px;width:3px;height:17px;background:#22c55e'></div>"
        f"<div style='position:absolute;left:{pos(sl):.1f}%;top:14px;font-size:11px;color:#fb7185;white-space:nowrap'>SL {pnl_s(sl)}</div>"
        f"<div style='position:absolute;left:{pos(tp):.1f}%;top:14px;font-size:11px;color:#4ade80;white-space:nowrap'>TP {pnl_s(tp)}</div></div>",
        unsafe_allow_html=True)


@st.cache_resource
def get_engine(mode):
    return Engine(mode)


def tag_of(eng):
    return "paper" if eng.mode == "Paper Trade" else "live"


def creds_of(tag):
    """Only Live Trade credentials are stored in this Streamlit session; Paper Trade needs none."""
    return st.session_state.setdefault("creds", {}).setdefault(tag, {"uid": "", "key": "", "sec": ""})


@st.fragment(run_every=3)
def excel_button(eng):
    st.download_button("⬇ Download Excel", eng.excel_bytes(), eng.trade_xlsx,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True,
        key=f"{tag_of(eng)}_xl")


@st.dialog("Stop bot and close open positions?")
def confirm_stop(eng):
    st.warning("Yes stops the worker, closes every open position in this mode, and retains final booked P&L on the dashboard. Paper closes are simulated; Live closes send real production orders.")
    yes, no = st.columns(2)
    if yes.button("Yes — stop and close all", type="primary", use_container_width=True, key=f"{tag_of(eng)}_stop_yes"):
        err = eng.manual_close("Stop Bot confirmed")
        if err: st.error(err)
        else: st.success("Bot stopped. Positions closed and final P&L saved.")
        st.rerun()
    if no.button("No — continue trading", use_container_width=True, key=f"{tag_of(eng)}_stop_no"):
        st.rerun()


@st.dialog("Close all positions?")
def confirm_close(eng):
    st.warning("This closes every open contract in the selected environment. Verify the selected account. Live Trade submits real closing orders.")
    yes, no = st.columns(2)
    if yes.button("Yes — close all positions", type="primary", use_container_width=True, key=f"{tag_of(eng)}_yes"):
        err = eng.manual_close("Close All Positions confirmed")
        if err: st.error(err)
        else: st.success("All positions closed. Final P&L retained on the dashboard.")
        st.rerun()
    if no.button("No — cancel", use_container_width=True, key=f"{tag_of(eng)}_no"):
        st.rerun()


def live_view(eng):
    """Redesigned dashboard showing conservative liquidation-based protection telemetry."""
    s, tag = eng.s, tag_of(eng)
    phase = s.get("phase", "idle")
    is_ironfly = phase == "ironfly" or (phase == "closed" and s.get("completed_phase") == "ironfly")
    strategy_name = "STRADDLE WITH HEDGE · IRON FLY" if is_ironfly else "STRANGLE"
    state_map = {"idle":"READY", "strangle":"STRANGLE · MONITORING",
                 "ironfly":"IRON FLY · MONITORING", "closed":"CLOSED"}
    state = state_map.get(phase, phase.upper())
    analysis = eng.analysis()
    net = eng.net_pnl() if s.get("legs") else 0.0
    open_legs = eng.open_legs()

    st.markdown(f"<div class='strategy-banner'><span class='strategy-icon'>{'🛡️' if is_ironfly else '⚖️'}</span><div><div class='strategy-kicker'>{strategy_name}</div><div class='strategy-sub'>{'Short straddle protected by call and put wings' if is_ironfly else 'Short Call & Put · Premium Balanced'}</div></div><span class='state-pill'>{state}</span></div>", unsafe_allow_html=True)

    if s.get("initial_strangle_max_profit") is not None:
        ref_profit = float(s["initial_strangle_max_profit"])
        st.caption(f"Initial Strangle Max Profit reference: {pnl_s(ref_profit)} · v1.10 overall profit target: {pnl_s(STRANGLE_TAKE_PROFIT_FRACTION * ref_profit)} ({STRANGLE_TAKE_PROFIT_FRACTION:.0%}) · Strangle auto-exit first; after Iron Fly conversion target remains active")

    # KPI strip
    if analysis:
        max_profit, max_loss = analysis["max_profit"], analysis["max_loss"]
        max_loss_text = "Unlimited" if max_loss is None else pnl_s(max_loss)
        kpi = st.columns(5, gap="small")
        with kpi[0]: metric_card("BTC Spot", f"{eng.spot:,.2f}" if eng.spot else "—", "₿")
        with kpi[1]: metric_card("Max Profit", money(max_profit), "🏆")
        with kpi[2]: metric_card("Max Loss", max_loss_text, "⚠️")
        if is_ironfly:
            be=analysis.get("be")
            with kpi[3]: metric_card("Breakeven", " / ".join(f"{x:,.0f}" for x in be) if be else "—", "🎯")
            with kpi[4]: metric_card("Net SGL Booked", pnl_s(float(s.get("nps") or 0)), "💰")
        else:
            with kpi[3]: metric_card("Live P&L", pnl_s(net), "📊")
            with kpi[4]: metric_card("Profit Booked", pnl_s(eng.booked_strangle_profit()), "💰")
    else:
        kpi=st.columns(5,gap="small")
        with kpi[0]: metric_card("BTC Spot", f"{eng.spot:,.2f}" if eng.spot else "—", "₿")
        with kpi[1]: metric_card("Max Profit", money(float(s.get("fly_max_profit") or 0)) if is_ironfly else "—", "🏆")
        saved_loss=s.get("fly_max_loss")
        with kpi[2]: metric_card("Max Loss", pnl_s(-float(saved_loss)) if is_ironfly and saved_loss is not None else ("Unlimited" if phase=="strangle" else "—"), "⚠️")
        if is_ironfly:
            be=s.get("fly_breakeven") or []
            with kpi[3]: metric_card("Breakeven", " / ".join(f"{x:,.0f}" for x in be) if be else "—", "🎯")
            with kpi[4]: metric_card("Net SGL Booked", pnl_s(float(s.get("nps") or 0)), "💰")
        else:
            with kpi[3]: metric_card("Trade P&L", pnl_s(float(s.get("final") or net)), "📊")
            with kpi[4]: metric_card("Profit Booked", pnl_s(eng.booked_strangle_profit()), "💰")

    if is_ironfly:
        st.markdown("#### 🛡️ Profit protection command center")
        st.info("V1.10 profit goal: exit all positions at an overall liquidation estimate of +30% of the initial Strangle max-profit reference. This target is checked after Iron Fly conversion too. Existing protection/risk exits may close earlier, and execution or outages can prevent achieving the target; this is not a guaranteed minimum profit.")
        mark_net = float(s.get("mark_net_pnl", net))
        exec_net = float(s.get("liquidation_net_pnl", eng.liquidation_net_pnl()))
        floor_val = float(s.get("active_profit_floor", s.get("sl") or 0.0))
        trigger_val = float(s.get("protection_trigger", floor_val + PROTECTION_MIN_BUFFER_USD))
        buffer_val = float(s.get("protection_buffer", PROTECTION_MIN_BUFFER_USD))
        peak_val = float(s.get("fly_net_peak", 0.0))
        health, age, failures = eng.data_health_snapshot()
        health_color = {"HEALTHY":"success", "DEGRADED":"warning", "CRITICAL":"error", "UNKNOWN":"info"}.get(health,"info")
        rest_note = "No successful REST snapshot yet" if age >= 999999 else ("Last successful REST snapshot is stale" if health in ("DEGRADED", "CRITICAL") else "Latest REST snapshot within freshness threshold")
        st.markdown(f"**REST market data:** :{health_color}[{health}] · last success age {age:.1f}s · failures {failures} · {rest_note}")
        if phase in ("strangle", "ironfly") and health in ("DEGRADED", "CRITICAL"):
            st.error("MARKET DATA OUTAGE / DEGRADED · Active position management may be delayed or unavailable. Verify open positions, orders, and risk directly on Delta Exchange. Do not assume the bot can close at its displayed floor/stop. v1.9 backoff and Strangle stop do not automatically close using stale prices; protection may be unavailable during outages.")
        if eng.mode == "Live Trade" and s.get("reconciliation_status") not in (None, "IDLE", "POSITION_FLAT_CONFIRMED", "POSITION_MATCH_CONFIRMED"):
            st.error(f"LIVE ORDER / POSITION RECONCILIATION: {s.get('reconciliation_status')} · Do not restart or assume flat. Verify open orders and positions directly on Delta Exchange.")
        feed=eng.feed
        if feed and feed.enabled and feed.last_message:
            stream_age=max(0.0,time.time()-feed.last_message)
            ws_connected=bool(feed.ws and getattr(feed.ws,"sock",None) and getattr(feed.ws.sock,"connected",False))
            stream_state="FRESH" if ws_connected and stream_age<=WS_QUOTE_MAX_AGE_SECONDS else ("STALE" if ws_connected else "DISCONNECTED")
            st.caption(f"Public WebSocket ob_l1: {stream_state} · last message {stream_age:.1f}s ago · socket {'connected' if ws_connected else 'closed'} · {feed.last_error or 'no recent error'}")
        else:
            st.caption(f"Public WebSocket ob_l1: {'UNAVAILABLE' if not feed or not feed.enabled else 'WAITING'} · REST protection fallback remains active · {feed.last_error if feed else 'not started'}")
        pcols=st.columns(4,gap="small")
        with pcols[0]: metric_card("Booked Strangle / SGL", pnl_s(float(s.get("nps") or 0)), "💰")
        with pcols[1]: metric_card("Mark P&L", pnl_s(mark_net), "📊")
        with pcols[2]: metric_card("Liquidation P&L", pnl_s(exec_net), "⚡")
        with pcols[3]: metric_card("High-water peak", pnl_s(peak_val), "🏔️")
        qcols=st.columns(4,gap="small")
        with qcols[0]: metric_card("Protected floor", pnl_s(floor_val), "🛡️")
        with qcols[1]: metric_card("Early exit trigger", pnl_s(trigger_val), "🚨")
        with qcols[2]: metric_card("Spread buffer", pnl_s(buffer_val), "↔️")
        with qcols[3]: metric_card("Arm status", "ARMED" if s.get("tp_armed") else "WAITING", "🎯")
        st.progress(min(1.0,max(0.0,exec_net/max(1.0,trigger_val))),text=f"Liquidation estimate {pnl_s(exec_net)} · early trigger {pnl_s(trigger_val)}")
        st.caption(f"V1.10 overall profit target: {pnl_s(float(s.get("overall_profit_target") or 0.0))} (30% of initial Strangle max-profit reference). Checked by fast stream and REST. Target is not guaranteed. Exit trigger is intentionally buffered above the protected floor. Liquidation P&L uses ask to buy back shorts and bid to sell hedges; marks are displayed separately. Retention ladder: 50% baseline; 75% at $150, 85% at $250, and 90% at $400 peak milestones. Buffer capped at $15 plus a floor-relative early allowance capped at $10. Protection remains an estimate; slippage can exceed limits.")
        if health in ("DEGRADED","CRITICAL"):
            st.warning("Market-data health degraded. Engine blocks new strategy decisions until a fresh snapshot is available. Live operators must verify open orders/positions directly on the exchange; stale data cannot guarantee an automated close.")
    elif phase=="strangle":
        st.info(f"v1.10 Strangle Monitoring · 30% early profit target checked before adjustments/conversion · Ratio {RATIO_LIMIT:.0f}:1 · Straddle Delta Range {STRADDLE_MIN:.0%}–{STRADDLE_MAX:.0%}.")
        credit_ref = float(s.get("strangle_initial_credit", s.get("initial_strangle_max_profit", 0.0)) or 0.0)
        loss_stop = s.get("strangle_loss_stop")
        if loss_stop is None and credit_ref > 0:
            loss_stop = -STRANGLE_MAX_LOSS_FRACTION * credit_ref
        st.warning(f"STRANGLE RISK STOP · {pnl_s(float(loss_stop)) if loss_stop is not None else 'Unavailable'} · {STRANGLE_MAX_LOSS_FRACTION:.0%} of initial credit reference ({pnl_s(credit_ref)}). Evaluated using executable liquidation estimate on REST monitor ticks; slippage, data outages, gaps and fill delays can exceed this threshold.")

    st.markdown("#### 📊 Strategy Workspace")
    with st.container(border=True):
        st.markdown("**🧾 Position ledger**")
        hist=eng.table()
        if not hist.empty:
            st.dataframe(color_money_table(hist),hide_index=True,use_container_width=True,height=345)
            if is_ironfly:
                fly_pnl=net-float(s.get("nps") or 0)
                st.markdown(f"<div class='profit-footer'><span>🛡️ POST-CONVERSION · STRADDLE + HEDGE</span><strong class='{value_class(fly_pnl)}'>{pnl_s(fly_pnl)}</strong></div>",unsafe_allow_html=True)
            else:
                booked=eng.booked_strangle_profit()
                st.markdown(f"<div class='profit-footer'><span>💰 BOOKED STRANGLE PROFIT</span><strong class='{value_class(booked)}'>{pnl_s(booked)}</strong></div>",unsafe_allow_html=True)
        else:
            st.info("Trade ledger will populate after the first option legs are opened.")

    with st.expander("🗒️ Execution activity · latest 30 groups",expanded=False):
        if eng.sets:
            for item in eng.sets[:30]:
                st.markdown(f"**{item['heading']}**")
                st.code("\n".join(reversed(item["lines"])) or "—",language="text")
        else:
            st.caption("Activity will appear when the engine logs its first event.")



@st.fragment(run_every=3)
def trade_tab(eng):
    tag=tag_of(eng)
    if eng.mode=="Paper Trade":
        st.info(f"🧪 PAPER SIMULATION · Public market data · {eng.base_url} · Credentials not needed · Local simulated fills only.")
    else:
        st.error(f"🔴 LIVE PRODUCTION · {eng.base_url} · Authenticated orders · Real money risk.")


    if eng.s.get("phase") == "closed":
        final = float(eng.s.get("final") or 0.0)
        result_label = "PROFIT" if final >= 0 else "LOSS"
        result_color = "#35d399" if final >= 0 else "#fb7185"
        st.markdown(
            f"<div class='closed-summary'><div class='closed-summary-title'>TRADE SET COMPLETED · POSITION FLAT CONFIRMED</div>"
            f"<div class='closed-summary-sub'>The trade is closed and archived. Start a new trade in this environment when ready.</div>"
            f"<div class='closed-summary-pnl' style='color:{result_color}'>{pnl_s(final)} <span class='closed-summary-result'>{result_label}</span></div></div>",
            unsafe_allow_html=True)
        if eng.mode == "Live Trade":
            if not LIVE_TRADING_ENABLED:
                st.error(f"LIVE ORDER PLACEMENT LOCKED · {BOT_RELEASE} default safety setting. Live account inspection and reduce-only manual closing remain available.")
            if s.get("exchange_net_realized_pnl") is not None:
                st.success(f"Exchange fee-reconciled net realised P&L: {pnl_s(float(s['exchange_net_realized_pnl']))} · fees {pnl_s(-float(s.get('exchange_fees_total') or 0.0))}")
            else:
                st.warning("Exchange net P&L is not yet fee-reconciled. The displayed trade result is gross strategy P&L; verify order commissions on Delta Exchange.")
        st.markdown("#### Start a new trade")
        rc1, rc2, rc3 = st.columns([1, 1.25, 1.25], gap="medium")
        with rc1:
            restart_lots = st.number_input("Lot quantity", min_value=10,
                max_value=LIVE_MAX_LOTS if eng.mode == "Live Trade" else 100000,
                value=10, step=10, key=f"{tag}_restart_lots")
        with rc2:
            restart_exp = st.date_input("Expiry", value=default_expiry(),
                min_value=now_ist().date(), format="DD/MM/YYYY", key=f"{tag}_restart_exp")
        with rc3:
            st.markdown("<div class='control-button-offset'></div>", unsafe_allow_html=True)
            if st.button("▶ Start New Trade", type="primary", use_container_width=True,
                         disabled=(eng.mode == "Live Trade" and not LIVE_TRADING_ENABLED),
                         key=f"{tag}_restart_start"):
                err = None
                if not eng.connected:
                    if eng.mode == "Paper Trade":
                        err = eng.connect()
                    else:
                        credentials = creds_of(tag)
                        err = eng.connect(credentials["key"].strip(), credentials["sec"].strip())
                err = err or eng.start(restart_lots, restart_exp)
                if err:
                    st.error(err)
                else:
                    st.rerun()
        st.caption("No new trade is started automatically. Paper mode uses simulated fills only; Live mode submits real exchange orders.")
        excel_button(eng)
        return

    elif eng.mode == "Live Trade":
        wallet = eng.refresh_wallet_snapshot()
        st.markdown("#### 💳 Live Account & Margin Dashboard")
        wstatus = eng.wallet_api_status
        status_color = "success" if wstatus == "CONNECTED · OK" else ("warning" if wstatus == "NOT CONNECTED" else "error")
        st.markdown(f"**Account API status:** :{status_color}[{wstatus}]")
        if wallet:
            asset = wallet.get("asset", "USD")
            fmt = lambda val: "—" if val is None else (f"{val:,.4f} {asset}" if asset not in ("USD", "USDT") else f"{val:,.2f} {asset}")
            wallet_cols = st.columns(4, gap="small")
            with wallet_cols[0]: metric_card("Margin Available", fmt(wallet["available_balance"]), "💰")
            with wallet_cols[1]: metric_card("Order Margin Used", fmt(wallet["order_margin"]), "📑")
            with wallet_cols[2]: metric_card("Wallet Balance", fmt(wallet["balance"]), "🏦")
            with wallet_cols[3]: metric_card("Position Margin", fmt(wallet["position_margin"]), "🔒")
            last_ts = eng.wallet_last_success.strftime("%d-%b-%Y %H:%M:%S IST") if eng.wallet_last_success else "—"
            if eng.wallet_api_status == "CONNECTED · OK":
                st.caption(f"Last successful refresh: {last_ts} · Refresh interval: up to 5 seconds")
            else:
                st.warning(f"Cached wallet data · Last successful refresh: {last_ts} · API status: {eng.wallet_api_status} · {eng.wallet_api_error or 'Connection not active'}")
        else:
            wallet_cols = st.columns(4, gap="small")
            for c, label in zip(wallet_cols, ["Margin Available", "Order Margin Used", "Wallet Balance", "Position Margin"]):
                with c: metric_card(label, "—", "⏳")
            st.caption(f"Last successful refresh: — · {eng.wallet_api_error or 'Connect Live account to retrieve wallet data.'}")
        st.caption("Values are read-only from the authenticated wallet-balance API. 'Order Margin Used' is the API's order_margin field; it represents exchange-reported margin reservation and may not equal a hypothetical new order's margin.")
        st.markdown("#### 🔎 Exchange Reconciliation · read-only")
        snap = eng.refresh_exchange_snapshot()
        if st.button("↻ Refresh exchange state", use_container_width=True, key=f"{tag}_exchange_refresh"):
            snap = eng.refresh_exchange_snapshot(force=True)
        if snap:
            positions = [x for x in snap.get("positions", []) if int(float(x.get("size") or 0)) != 0]
            active_orders = snap.get("active_orders", [])
            c1,c2,c3 = st.columns(3, gap="small")
            with c1: metric_card("Open BTC positions", str(len(positions)), "📌")
            with c2: metric_card("Active BTC orders", str(len(active_orders)), "🧾")
            with c3:
                ts = eng.exchange_snapshot_at.strftime("%d-%b-%Y %H:%M:%S IST") if eng.exchange_snapshot_at else "—"
                st.caption(f"Last successful exchange refresh: {ts}")
            if snap.get("position_identity_unknown"):
                st.error("EXCHANGE POSITION IDENTITY UNKNOWN · the real-time position endpoint returned a nonzero row without a contract symbol. The bot will not confirm flat or permit automated restart.")
            if positions:
                try:
                    exchange_unrealized = sum(float(x.get("unrealized_pnl") or 0) for x in positions if x.get("unrealized_pnl") not in (None, ""))
                    exchange_realized_open_positions = sum(float(x.get("realized_pnl") or 0) for x in positions if x.get("realized_pnl") not in (None, ""))
                    pnlc1,pnlc2 = st.columns(2)
                    with pnlc1: metric_card("Exchange Unrealized P&L", pnl_s(exchange_unrealized), "📈")
                    with pnlc2: metric_card("Exchange Realized P&L · open positions", pnl_s(exchange_realized_open_positions), "🧾")
                except (TypeError, ValueError):
                    st.caption("Exchange P&L roll-up unavailable: API returned a non-numeric field.")
                rows=[{"Contract":x.get("product_symbol") or x.get("symbol"),"Size":x.get("size"),
                       "Entry Price":x.get("entry_price"),"Mark Price":x.get("mark_price"),
                       "Unrealized P&L (exchange)":x.get("unrealized_pnl"),
                       "Realized P&L (exchange position)":x.get("realized_pnl"),"Commission":x.get("commission")} for x in positions]
                st.dataframe(rows,hide_index=True,use_container_width=True)
            else:
                st.success("Exchange reports no open BTC positions in the latest snapshot.")
            if active_orders:
                rows=[{"Order ID":x.get("id") or x.get("order_id"),"Contract":x.get("product_symbol") or x.get("symbol"),
                       "Side":x.get("side"),"Size":x.get("size"),"Filled":x.get("filled_size"),"State":x.get("state")} for x in active_orders]
                st.dataframe(rows,hide_index=True,use_container_width=True)
            if eng.s.get("phase") in ("strangle","ironfly"):
                expected={x["sym"]:(int(x.get("lots",0))-int(x.get("closed_lots",0)))*(-1 if x.get("side")=="S" else 1) for x in eng.open_legs()}
                actual={str(x.get("product_symbol") or x.get("symbol") or ""):int(float(x.get("size") or 0)) for x in positions}
                mismatch={sym:{"bot_expected":qty,"exchange_actual":actual.get(sym,0)} for sym,qty in expected.items() if actual.get(sym,0)!=qty}
                if mismatch or active_orders:
                    eng.s.update(reconciliation_status="RECONCILIATION_REQUIRED",exit_state="RECONCILIATION_REQUIRED")
                    eng.save_state()
                    st.error(f"BOT / EXCHANGE RECONCILIATION REQUIRED · position mismatch={mismatch} · active BTC orders={len(active_orders)}. Do not resume Live automation until resolved.")
                else:
                    st.success("Open strategy-leg quantities match the exchange snapshot and no BTC orders are active. Closed fills, fees and total realised P&L still require separate reconciliation.")
            st.caption("Exchange open-position P&L is not a complete closed-trade P&L or fee ledger. Do not treat it as the final net result.")
        else:
            st.error(f"Exchange snapshot unavailable: {eng.exchange_snapshot_error or 'No successful response'}. Do not assume the account is flat.")

    with st.container(border=True):
        st.markdown("#### 🎛️ Trade controls")
        live_confirmed=st.checkbox("I acknowledge and confirm that Live Trade can submit real orders",key="live_confirm") if eng.mode=="Live Trade" else True
        if eng.mode == "Live Trade":
            if not LIVE_TRADING_ENABLED:
                st.error(f"LIVE ORDER PLACEMENT LOCKED · {BOT_RELEASE} default safety setting. You can authenticate and inspect exchange positions/orders; reduce-only manual Close All remains available. Complete the Paper and account-side acceptance tests before changing LIVE_TRADING_ENABLED.")
            st.warning(f"{BOT_RELEASE} Live Trade limit: maximum {LIVE_MAX_LOTS} lots. This cap is a software guardrail, not a safe-size recommendation. The v1.8 Paper log showed repeated REST timeout/DNS/connection-reset events; live execution should not be tested at 100 lots until market-data stability and order reconciliation are demonstrated at a smaller size.")
        if eng.s.get("phase") in ("strangle", "ironfly") and eng.data_health in ("DEGRADED", "CRITICAL"):
            st.error("ACTIVE TRADE WITH MARKET-DATA PROBLEM · Management and exits may be delayed. Verify the live position and orders directly at the exchange. Bot will not submit an exit using stale prices.")
        lot_col,expiry_col,actions=st.columns([1,1.35,3.2],gap="medium")
        with lot_col:
            lots=st.number_input("Order lot quantity",min_value=10,max_value=LIVE_MAX_LOTS if eng.mode=="Live Trade" else 100000,value=10,step=10,key=f"{tag}_lots")
        with expiry_col:
            expd=st.date_input("Expiry date",value=default_expiry(),min_value=now_ist().date(),format="DD/MM/YYYY",key=f"{tag}_exp")
        with actions:
            st.markdown("<div style='height:27px'></div>",unsafe_allow_html=True)
            cstart,cstop,cexcel,cclose=st.columns(4,gap="small")
            with cstart:
                if st.button("▶ Start",type="primary",disabled=eng.running() or not live_confirmed or (eng.mode == "Live Trade" and not LIVE_TRADING_ENABLED),use_container_width=True,key=f"{tag}_start"):
                    err=None
                    if not eng.connected:
                        if eng.mode=="Paper Trade":err=eng.connect()
                        else:
                            credentials=creds_of(tag)
                            err=eng.connect(credentials["key"].strip(),credentials["sec"].strip())
                    err=err or eng.start(lots,expd)
                    if err:st.error(err)
                    else:st.rerun()
            with cstop:
                if st.button("■ Stop",disabled=not eng.running(),use_container_width=True,key=f"{tag}_stop"):confirm_stop(eng)
            with cexcel:excel_button(eng)
            with cclose:
                if st.button("✖ Close All",use_container_width=True,key=f"{tag}_close"):confirm_close(eng)
    live_view(eng)
# ---------------------------- Application shell ----------------------------
st.set_page_config(page_title=f"DelexCryptOSBot {BOT_RELEASE} | Trading Terminal",page_icon="📈",layout="wide")
st.markdown(THEME,unsafe_allow_html=True)
paper,live=get_engine("Paper Trade"),get_engine("Live Trade")
paper_status="RUNNING" if paper.running() else ("READY" if paper.s.get("phase") == "closed" else paper.s.get("phase", "idle").upper())
live_status="RUNNING" if live.running() else ("READY" if live.s.get("phase") == "closed" else live.s.get("phase", "idle").upper())
network_status=('CONNECTED' if paper.connected or live.connected else 'NOT CONNECTED')
now_label=f"{now_ist():%d %b %Y · %H:%M:%S} IST"
st.markdown(f"<div class='brand-header'><div class='brand-mark'>D</div><div><div class='brand-name'>DELEXCRYPTOS</div><div class='brand-sub'>BTCUSD OPTIONS · DELTA EXCHANGE INDIA · AUTOMATED TRADING COCKPIT</div></div><div class='header-right'><span class='pill pill-green'>● PAPER · {paper_status}</span> &nbsp; <span class='pill {'pill-red' if live.running() or live.s.get('phase') in ('strangle','ironfly') else 'pill-amber'}'>● LIVE · {live_status}</span><div class='header-time'>SYSTEM {network_status} · {now_label}</div></div></div>",unsafe_allow_html=True)
# Compact overview tiles reflect engine state; they do not calculate or alter strategy decisions.
active_eng=live if live.s.get("phase") in ("strangle","ironfly") or live.running() else paper
active_mode=active_eng.mode
active_phase=("READY · LAST TRADE CLOSED" if active_eng.s.get("phase") == "closed" else active_eng.s.get("phase","idle").upper())
active_pnl=pnl_s(active_eng.net_pnl()) if active_eng.s.get("legs") else pnl_s(float(active_eng.s.get("final") or 0))
active_spot=f"{active_eng.spot:,.2f}" if active_eng.spot else "—"
st.markdown(f"<div class='overview-strip'><div class='overview-tile'><div class='overview-label'>Monitoring Environment</div><div class='overview-value'>{active_mode}</div></div><div class='overview-tile'><div class='overview-label'>Trade State</div><div class='overview-value'>{active_phase}</div></div><div class='overview-tile'><div class='overview-label'>Current / Final P&amp;L</div><div class='overview-value'>{active_pnl}</div></div><div class='overview-tile'><div class='overview-label'>BTC Spot Reference</div><div class='overview-value'>{active_spot}</div></div></div>",unsafe_allow_html=True)
st.markdown(f"<div class='subtle'>{BOT_RELEASE} · Live Reconciliation & Stabilisation · Frozen strategy rules</div>",unsafe_allow_html=True)
BACKTEST_ENABLED = "--backtest" in sys.argv
_tab_names = ["⚙️ System Setup", "🧪 Paper Trading", "🔴 Live Trading"]
if BACKTEST_ENABLED:
    _tab_names.append("📊 Backtest")
_tab_objects = st.tabs(_tab_names)
tab_cfg, tab_paper, tab_live = _tab_objects[:3]
with tab_cfg:
    st.markdown("### Exchange & account configuration")
    st.caption("Configure public market-data access for Paper simulation or production authentication for Live trading.")
    st.markdown("""#### 📲 Mobile push notifications (ntfy)
Install the ntfy app on Android/iPhone, subscribe to a long random topic, then enter the same topic below. Topic names are public; do not use a short or guessable name.""")
    push_col1, push_col2 = st.columns([2,1], gap="medium")
    with push_col1:
        push_topic_ui = st.text_input("Private ntfy topic name", value=PUSH_TOPIC, placeholder="e.g. delex-alerts-<long-random-string>", key="push_topic_cfg")
        push_enable_ui = st.checkbox("Enable push notifications", value=PUSH_ENABLED, key="push_enabled_cfg")
    with push_col2:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.button("Save push settings", use_container_width=True, key="push_save_cfg"):
            if push_enable_ui and not _valid_push_topic(push_topic_ui):
                st.error("Topic must be 8–128 characters using only letters, numbers, hyphens or underscores. Use a long random topic for privacy.")
            else:
                err = _save_push_config(push_topic_ui, push_enable_ui)
                if err: st.error(f"Could not save push settings: {err}")
                else: st.success("Push settings saved locally.")
        if st.button("Send test push", use_container_width=True, key="push_test_cfg"):
            if not _valid_push_topic(push_topic_ui): st.error("Enter a topic 8–128 characters long using letters, numbers, hyphens or underscores.")
            else:
                _push_send(push_topic_ui.strip(), "DelexCryptBot · Test notification", f"Test push received from DelexCryptBot {BOT_RELEASE} at {stamp()} IST. If you see this, push delivery is working.", 4, ["white_check_mark"])
                st.info("Test request sent asynchronously. Check the ntfy app. If it is not received, verify the topic subscription and internet connection.")
    st.caption("Push alerts are best-effort and asynchronous. They never control or delay order placement, risk checks, or exits. The app sends selected trading events only.")
    st.divider()
    config_left,config_right=st.columns([1.15,1],gap="large")
    with config_left:
        with st.container(border=True):
            st.markdown("#### 🔌 Connect an environment")
            env_name=st.radio("Environment selection",list(ENVIRONMENTS),horizontal=False,key="cfg_env")
            env=ENVIRONMENTS[env_name]
            eng=paper if env["mode"]=="Paper Trade" else live
            tag=tag_of(eng)
            credentials=creds_of(tag)
            st.markdown(f"**API host**  \\n`{env['url']}`")
            st.divider()
            if env["mode"]=="Paper Trade":
                st.markdown("**Paper market data**")
                st.success("No API key required. Public BTC spot and options data; All orders are simulated locally. No exchange orders.")
                if st.button("Connect Paper market data",type="primary",use_container_width=True,key="paper_connect"):
                    err=eng.connect()
                    if err:st.error(err)
                    else:st.success("Public data connection is ready.")
            else:
                st.markdown("**Live production credentials**")
                st.warning("REAL PRODUCTION ORDERS. Use restricted API permissions and review account/IP restrictions. v2.0.6 reconciles Live entry/exit fills and exposes exchange positions/orders. Verify the Exchange Reconciliation panel and Delta account directly after any uncertain event.")
                credentials["uid"]=st.text_input("User ID (optional)",value=credentials["uid"],key="cfg_live_uid")
                credentials["key"]=st.text_input("API Key",value=credentials["key"],type="password",key="cfg_live_key")
                credentials["sec"]=st.text_input("API Secret",value=credentials["sec"],type="password",key="cfg_live_sec")
                if st.button("Authenticate Live connection",type="primary",use_container_width=True,key="live_connect"):
                    err=eng.connect(credentials["key"].strip(),credentials["sec"].strip())
                    if err:st.error(err)
                    else:st.success("Production authentication succeeded.")
            st.caption("Credentials remain session-only in the current UI; avoid running this on shared devices.")
    with config_right:
        with st.container(border=True):
            st.markdown("#### 📡 Connection overview")
            for item in (paper,live):
                connected=item.connected
                color="pill-green" if connected else "pill-amber"
                status="CONNECTED" if connected else "OFFLINE"
                phase="Worker active" if item.running() else ("Open strategy saved" if item.s["phase"] in ("strangle","ironfly") else "Worker stopped")
                st.markdown(f"<div style='display:flex;justify-content:space-between;align-items:center'><b>{item.mode}</b><span class='pill {color}'>● {status}</span></div>",unsafe_allow_html=True)
                st.caption(f"{item.env_name} · {item.base_url}")
                st.caption("Public feed / simulation" if item.mode=="Paper Trade" else "Production API / real-order mode")
                if item.running():st.success(phase)
                elif item.s["phase"] in ("strangle","ironfly"):st.warning(phase)
                else:st.caption(phase)
                st.divider()
            st.markdown("**Engine cadence**")
            st.caption("Strategy worker: 5 sec · Data warning 5 sec / critical 10 sec · IST. Profit protection uses executable-close estimate and spread buffer.")
            st.caption("Paper and Live have separate local state and logs. Cross-mode open-position guard is enabled.")
with tab_paper:
    trade_tab(paper)
with tab_live:
    trade_tab(live)


# Backtest workspace is opt-in and has no path to the exchange order adapter.
if BACKTEST_ENABLED:
    with _tab_objects[3]:
        st.markdown("### 📊 Backtest & Trade Replay")
        st.caption("Read-only research workspace. No exchange orders are sent from this tab.")
        replay_mode = st.radio("Workspace", ["Exact Trade Replay · recorded quotes", "Historical Backtest · date range"], horizontal=True, key="bt_mode")
        if replay_mode.startswith("Exact"):
            st.markdown("#### Recorded Paper quote tape")
            st.info("Exact quote-tape playback requires snapshots recorded by v2.0.5. This first release captures spot and option bid/ask/mark/delta snapshots; it does not yet re-run the Strategy Engine or simulate historical order fills. Do not interpret this viewer as a strategy P&L replay.")
            tape_upload = st.file_uploader("Load a recorded quote-tape JSONL file", type=["jsonl", "txt"], key="bt_tape_upload")
            tape_path = PAPER_TAPE
            if os.path.exists(tape_path):
                with open(tape_path, "rb") as _f:
                    _local_bytes = _f.read()
                st.download_button("⬇ Download current Paper quote tape", _local_bytes, "paper_market_tape.jsonl", "application/x-ndjson", key="bt_tape_download")
                st.caption(f"Local recorder: {tape_path} · {os.path.getsize(tape_path):,} bytes")
            if tape_upload is not None:
                tape_rows = _load_quote_tape(tape_upload)
                if tape_rows:
                    idx = st.slider("Replay snapshot", 0, len(tape_rows)-1, 0, key="bt_snapshot_idx")
                    snap = tape_rows[idx]
                    k1,k2,k3=st.columns(3)
                    k1.metric("Snapshot", f"{idx+1:,} / {len(tape_rows):,}")
                    k2.metric("BTC Spot", f"{float(snap.get('spot') or 0):,.2f}")
                    k3.metric("Option contracts", f"{len(snap.get('options', [])):,}")
                    st.caption(f"Timestamp (IST): {snap.get('timestamp_ist','—')} · Expiry: {snap.get('expiry','—')}")
                    st.dataframe(pd.DataFrame(snap.get("options", [])), use_container_width=True, hide_index=True)
                    st.download_button("⬇ Download selected snapshot", json.dumps(snap, indent=2, default=str), f"quote_snapshot_{idx+1}.json", "application/json", key="bt_snapshot_download")
                else:
                    st.error("No valid v1 quote-tape snapshots found. Expected JSONL records with schema delexcryptos.quote_tape.v1.")
            elif not os.path.exists(tape_path):
                st.warning("No Paper quote tape has been recorded yet. Connect and run Paper monitoring in v2.0.5 to start collecting snapshots.")
        else:
            st.markdown("#### Historical date-range backtest")
            st.warning("Not enabled in this release. The current live Engine obtains the current option chain and does not expose a historical option-chain provider or a fully separated historical execution adapter. BTC OHLC candles alone cannot faithfully reproduce option bid/ask fills, 3:1 adjustments, conversion costs, or protection exits. This mode will be enabled only when the same Strategy Engine can be driven by historical option quotes and simulated fills; no synthetic performance result is presented here.")
            st.caption("Planned inputs: start/end date, expiry selection, lot size, quote source, spread/slippage and fee assumptions. Historical mode must remain read-only.")
