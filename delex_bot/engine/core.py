"""Core Engine class: connection, persistence, order routing, lifecycle, and reporting."""

import json
import os
import threading
import time
import numpy as np
import pandas as pd

from ..config import (
    BASE_DIR,
    BOT_RELEASE,
    COLUMNS,
    DATA_CRITICAL_SECONDS,
    DATA_FAILURE_CRITICAL_COUNT,
    DATA_WARN_SECONDS,
    FAST_PROTECTION_SECONDS,
    LIVE_MAX_LOTS,
    LIVE_TRADING_ENABLED,
    LOT_BTC,
    MODE_ENV,
    MODE_URL,
    ORDER_RECONCILE_WAIT_SECONDS,
    POLL_SECONDS,
    REST_FAILURE_BACKOFF,
    WS_QUOTE_MAX_AGE_SECONDS,
)
from ..exchange import Delta, OrderError, PublicOptionFeed
from ..notifications import PUSH_ENABLED, PUSH_TOPIC, notify_event
from ..storage import (
    append_trade_to_excel,
    atomic_write,
    build_excel_bytes,
    new_state,
    record_paper_market_snapshot,
)
from ..utils import effective_expiry, intrinsic, money, now_ist, pnl_curve, pnl_s, stamp
from .reconciliation import ReconciliationMixin
from .strategy import StrategyMixin


class Engine(ReconciliationMixin, StrategyMixin):
    """Autonomous options trading engine for Paper simulation and Live execution."""

    def __init__(self, mode):
        self.mode, self.connected = mode, False
        self.base_url, self.env_name = MODE_URL[mode], MODE_ENV[mode]
        self.client, self.th, self.stop = None, None, threading.Event()
        tag = "Paper" if mode == "Paper Trade" else "Live"
        self.state_file = os.path.join(BASE_DIR, f"DelexCryptOS_{tag}_state.json")
        self.log_json = os.path.join(BASE_DIR, f"DelexCryptOS_{tag}_log.json")
        self.log_txt = os.path.join(BASE_DIR, f"DelexCryptOS_{tag}_log.txt")
        self.trade_xlsx = os.path.join(BASE_DIR, f"DelexCryptOS_{tag}_Trades.xlsx")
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

        if os.path.exists(self.state_file):
            with open(self.state_file, encoding="utf-8") as f:
                self.s = json.load(f)
        else:
            self.s = new_state()
        if not isinstance(self.s, dict):
            self.s = new_state()
        self.s.setdefault("phase_audit", [])
        trace = self.s.get("protection_trace", [])
        self.protection_trace = trace if isinstance(trace, list) else []
        self.last_protection_skip_log = 0.0
        if os.path.exists(self.log_json):
            with open(self.log_json, encoding="utf-8") as f:
                self.sets = json.load(f)
        else:
            self.sets = []
        if self.s.get("phase") in ("strangle", "ironfly") and not self.s.get("trade_heading") and self.sets:
            self.s["trade_heading"] = self.sets[0].get("heading", "")
            self.s["excel_archived"] = False
            self.save_state()

    def connect(self, key="", secret=""):
        if self.running():
            return "Stop the bot before connecting again."
        if self.mode == "Paper Trade":
            client = Delta("", "", self.base_url)
            try:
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

    def _save_log(self):
        atomic_write(self.log_json, json.dumps(self.sets, indent=1))
        text = "".join(
            st_["heading"] + "\n" + "\n".join("   " + x for x in st_["lines"]) + "\n\n"
            for st_ in self.sets
        )
        atomic_write(self.log_txt, text)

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
            notify_event(msg, self.mode)
        except Exception as notify_err:
            print(f"PUSH CLASSIFIER ERROR (non-blocking): {notify_err}", flush=True)

    def save_state(self):
        self.s["bot_release"] = BOT_RELEASE
        atomic_write(self.state_file, json.dumps(self.s, indent=1))

    def _send(self, side, sym, lots, price, reduce_only=False):
        if self.mode == "Paper Trade":
            self.log(f"PAPER SIMULATED {side} {sym} · {lots} lots @ {price:.1f} (no exchange order sent)")
            return None
        if not LIVE_TRADING_ENABLED and not reduce_only:
            raise OrderError(
                "Live order placement is locked in v2.0.6. Reduce-only closing orders remain available; "
                "complete acceptance tests and explicitly unlock Live first."
            )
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
                self.s.update(
                    reconciliation_status="RECONCILIATION_REQUIRED" if unresolved else "IDLE",
                    exit_state="RECONCILIATION_REQUIRED" if unresolved else "IDLE",
                )
                self.log(f"LIVE ENTRY NOT FILLED {row['sym']} · order {order_id} · state={state}; no strategy leg recorded.")
                self.save_state()
                raise OrderError(f"{row['sym']}: entry order {order_id} was not filled")
            if d["avg_price"] is None:
                self.s.update(phase="strangle", reconciliation_status="RECONCILIATION_REQUIRED", exit_state="RECONCILIATION_REQUIRED")
                self.log(f"LIVE ENTRY FILL PRICE MISSING {order_id}: {filled} filled; refusing requested-price substitution.")
                self.save_state()
                raise OrderError(f"{row['sym']}: exchange reports fills but no average fill price")
            actual_lots, actual_price = filled, d["avg_price"]
            audit = {
                "entry_order_id": str(order_id),
                "entry_requested_lots": requested_lots,
                "entry_filled_lots": filled,
                "entry_fill_price": actual_price,
                "entry_order_state": state,
                "entry_order_source": source,
                "entry_commission": d["commission"],
            }
        leg = dict(
            side=side,
            kind=row["kind"],
            strike=row["strike"],
            sym=row["sym"],
            lots=actual_lots,
            requested_lots=requested_lots,
            delta_in=row["delta"],
            entry=actual_price,
            t_in=stamp(),
            delta_out=None,
            exit=None,
            t_out=None,
            straddle="",
            fly="",
            phase_at_entry=str(self.s.get("phase", "strangle")),
            phase_at_exit=None,
            **audit,
        )
        self.s["legs"].append(leg)
        self.marks[row["sym"]] = row["mark"]
        self.log(
            f"{side} {row['kind']}-{row['strike']:.0f} @ {money(actual_price * leg['lots'] * LOT_BTC)}  ({why})"
            + (f" · exchange fill {actual_lots}/{requested_lots}" if self.mode == "Live Trade" else "")
        )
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
            leg.update(
                exit=price,
                t_out=stamp(),
                delta_out=row.get("delta", 0.0),
                closed_lots=int(leg["lots"]),
                phase_at_exit=str(self.s.get("phase", "strangle")),
            )
            self.log(
                f"{closing_side} {leg['kind']}-{leg['strike']:.0f} @ "
                f"{money(price * lots_to_close * LOT_BTC)}  (exit: {why}, P&L {pnl_s(self.leg_pnl(leg))})"
            )
            return

        self.s["reconciliation_status"] = "EXIT_IN_PROGRESS"
        self.save_state()
        response = self._send(closing_side, leg["sym"], lots_to_close, price, reduce_only=True)
        result = response.get("result", response) if isinstance(response, dict) else {}
        order_id = result.get("id") or result.get("order_id")
        if not order_id:
            self.s["reconciliation_status"] = "RECONCILIATION_REQUIRED"
            self.log(
                f"LIVE CLOSE ACKNOWLEDGEMENT UNCERTAIN {leg['sym']}: no order ID; "
                "no duplicate close submitted. Verify exchange orders/positions."
            )
            raise OrderError(f"{leg['sym']}: close acknowledgement has no order ID")

        status, source = None, ""
        deadline = time.time() + ORDER_RECONCILE_WAIT_SECONDS
        last_error = ""
        while time.time() < deadline:
            try:
                status, source = self._lookup_order_reconciled(order_id, initial=result)
                break
            except Exception as exc:
                last_error = str(exc)
                time.sleep(0.6)
        if status is None:
            self.s["reconciliation_status"] = "RECONCILIATION_REQUIRED"
            self.log(f"LIVE ORDER RECONCILIATION REQUIRED {order_id}: {last_error}; order was NOT resubmitted.")
            raise OrderError(f"{leg['sym']}: order {order_id} unresolved; no duplicate order sent")

        previous_closed_before_order = int(leg.get("closed_lots", 0))
        previous_avg_before_order = float(leg.get("partial_exit_price") or 0.0)

        state = str(status.get("state", "")).lower()
        unfilled = status.get("unfilled_size")
        filled_raw = status.get("filled_size")
        if filled_raw is not None:
            filled = max(0, min(lots_to_close, int(float(filled_raw))))
        elif unfilled is not None:
            filled = max(0, min(lots_to_close, lots_to_close - int(float(unfilled))))
        elif state == "closed":
            filled = lots_to_close
        else:
            filled = 0
        avg_fill = status.get("average_fill_price") or status.get("avg_fill_price") or status.get("fill_price")
        if state == "closed" and unfilled in (None, 0, "0") and filled == 0:
            filled = lots_to_close
        if filled > 0 and avg_fill not in (None, ""):
            avg_fill = float(avg_fill)
            total_closed = previous_closed_before_order + filled
            leg["partial_exit_price"] = (previous_avg_before_order * previous_closed_before_order + avg_fill * filled) / total_closed
            leg["closed_lots"] = total_closed
            if total_closed >= int(leg["lots"]):
                leg.update(
                    exit=leg["partial_exit_price"],
                    t_out=stamp(),
                    delta_out=row.get("delta", 0.0),
                    phase_at_exit=str(self.s.get("phase", "strangle")),
                )
        elif filled > 0:
            self.s["reconciliation_status"] = "RECONCILIATION_REQUIRED"
            self.log(f"LIVE FILL PRICE MISSING {order_id}: filled {filled}, refusing to fabricate realised P&L.")
            raise OrderError(f"{leg['sym']}: exchange reports fills but no average fill price")

        if filled < lots_to_close:
            if state not in ("closed", "cancelled", "rejected", "expired"):
                try:
                    self.client.cancel_order(order_id)
                except Exception as exc:
                    self.log(f"LIVE CANCEL REQUEST RESULT {order_id}: {exc}; reconciling original order via history")
                try:
                    status, source = self._lookup_order_reconciled(order_id)
                    state = str(status.get("state", "")).lower()
                    unfilled = status.get("unfilled_size")
                    filled_raw = status.get("filled_size")
                    if filled_raw is not None:
                        final_filled = int(float(filled_raw))
                    elif unfilled is not None:
                        final_filled = lots_to_close - int(float(unfilled))
                    elif state == "closed":
                        final_filled = lots_to_close
                    else:
                        final_filled = filled
                    avg2 = status.get("average_fill_price") or status.get("avg_fill_price") or status.get("fill_price")
                    if final_filled > filled and avg2 not in (None, ""):
                        avg2 = float(avg2)
                        total = previous_closed_before_order + final_filled
                        leg["partial_exit_price"] = (
                            previous_avg_before_order * previous_closed_before_order + avg2 * final_filled
                        ) / total
                        leg["closed_lots"] = total
                        if total >= int(leg["lots"]):
                            leg.update(
                                exit=leg["partial_exit_price"],
                                t_out=stamp(),
                                delta_out=row.get("delta", 0.0),
                                phase_at_exit=str(self.s.get("phase", "strangle")),
                            )
                        filled = final_filled
                except Exception as exc:
                    self.s["reconciliation_status"] = "RECONCILIATION_REQUIRED"
                    self.log(f"LIVE CANCEL/HISTORY RECONCILIATION REQUIRED {order_id}: {exc}")
                    raise OrderError(f"{leg['sym']}: original order {order_id} remains unresolved")

        if filled < lots_to_close:
            self.s["reconciliation_status"] = "PARTIALLY_CLOSED" if filled else "RECONCILIATION_REQUIRED"
            self.log(
                f"LIVE CLOSE PARTIAL {leg['sym']} · order {order_id} · filled {filled}/{lots_to_close} · "
                f"state={state} · source={source}; strategy halted; no duplicate close"
            )
            raise OrderError(f"{leg['sym']}: partial/unconfirmed close order {order_id}, filled {filled}/{lots_to_close}")

        leg["exit_order_id"] = str(order_id)
        leg["exit_filled_lots"] = int(filled)
        leg["exit_fill_price"] = float(leg.get("partial_exit_price") or avg_fill or 0.0)
        leg["exit_order_state"] = state
        leg["exit_order_source"] = source
        fee_raw = status.get("paid_commission") or status.get("commission")
        try:
            leg["exit_commission"] = float(fee_raw) if fee_raw not in (None, "") else None
        except (TypeError, ValueError):
            leg["exit_commission"] = None
        self.save_state()
        self.log(
            f"LIVE CLOSE RECONCILED {closing_side} {leg['kind']}-{leg['strike']:.0f} · order {order_id} · "
            f"{filled} lots · source={source} · exit: {why} · P&L {pnl_s(self.leg_pnl(leg))}"
        )

    def _record_protection_trace(self, source, decision, net_exec=None, floor=None, trigger=None, quote_health=None, detail=""):
        row = {
            "time_ist": stamp(),
            "source": source,
            "decision": decision,
            "liquidation_pnl": None if net_exec is None else round(float(net_exec), 4),
            "protected_floor": None if floor is None else round(float(floor), 4),
            "trigger": None if trigger is None else round(float(trigger), 4),
            "quote_health": quote_health or "UNKNOWN",
            "detail": str(detail)[:500],
        }
        trace = self.s.setdefault("protection_trace", [])
        trace.append(row)
        if len(trace) > 3000:
            del trace[:-3000]
        self.protection_trace = trace

    def leg_pnl(self, l):
        if l.get("exit") is not None:
            v = l["exit"]
            return (v - l["entry"]) * (-1 if l["side"] == "S" else 1) * l["lots"] * LOT_BTC
        closed_lots = int(l.get("closed_lots", 0))
        open_lots = max(0, int(l["lots"]) - closed_lots)
        realized = 0.0
        if closed_lots:
            v_closed = float(l.get("partial_exit_price") or l["entry"])
            realized = (v_closed - l["entry"]) * (-1 if l["side"] == "S" else 1) * closed_lots * LOT_BTC
        v_open = self.marks.get(l["sym"], l["entry"])
        open_pnl = (v_open - l["entry"]) * (-1 if l["side"] == "S" else 1) * open_lots * LOT_BTC
        return realized + open_pnl

    def net_pnl(self):
        return sum(self.leg_pnl(l) for l in self.s["legs"])

    def exchange_fee_summary(self):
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
                close_px = self.marks.get(leg["sym"], leg["entry"])
            else:
                close_px = row["ask"] if leg["side"] == "S" else row["bid"]
            total += (close_px - leg["entry"]) * (-1 if leg["side"] == "S" else 1) * leg["lots"] * LOT_BTC
        return total

    def open_legs(self):
        return [l for l in self.s["legs"] if l["exit"] is None]

    def start(self, lots, exp_date):
        if not self.connected:
            return "Not connected. Connect in the Config tab first."
        if self.mode == "Live Trade" and not LIVE_TRADING_ENABLED:
            return (
                "Live automated trading is locked in v2.0.6. Use Paper mode for testing; "
                "Live account inspection and reduce-only manual closing remain available."
            )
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
                    return (
                        "Saved Live trade is not safe to resume. Confirm that all exchange positions match "
                        "the saved strategy legs and that no BTC orders remain active."
                    )
            else:
                if s.get("reconciliation_status") in (
                    "RECONCILIATION_REQUIRED", "POSITION_STATUS_UNKNOWN", "PARTIALLY_CLOSED", "PARTIALLY_FILLED"
                ):
                    return "Live reconciliation is unresolved. Inspect the Exchange Reconciliation panel before starting a new trade."
                if open_positions or open_orders:
                    return (
                        f"Live start blocked: exchange reports {len(open_positions)} open BTC position(s) "
                        f"and {len(open_orders)} active order(s). Reconcile first."
                    )
        if s["phase"] in ("idle", "closed"):
            self.s = new_state()
            self.s.update(mode=self.mode, lots=int(lots), expiry=effective_expiry(exp_date))
        elif s["mode"] != self.mode:
            return f"Open {s['mode']} positions exist. Connect to {s['mode']}, or use Close All Position first."
        self.stop.clear()
        self.feed = PublicOptionFeed(self.s["expiry"])
        if self.feed.start():
            from datetime import datetime
            tok = datetime.strptime(self.s["expiry"], "%d-%m-%Y").strftime("%d%m%y")
            self.log(f"PUBLIC WEBSOCKET STARTED · ob_l1 subscribed to BTCUSD and BTC-{tok}")
        else:
            self.log(f"PUBLIC WEBSOCKET UNAVAILABLE · REST fallback active · {self.feed.last_error}")
        self.log(f"BOT STARTED · {BOT_RELEASE} · {self.mode} · expiry {self.s['expiry']} · {int(lots)} lots")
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
                self.data_health = (
                    "CRITICAL"
                    if failure_streak >= DATA_FAILURE_CRITICAL_COUNT or age >= DATA_CRITICAL_SECONDS
                    else "DEGRADED"
                )
                self.data_health_note = (
                    f"Market-data failure {failure_streak}; last success {age:.1f}s ago; REST retry in {retry_delay}s"
                )
                self.s.update(
                    data_health=self.data_health,
                    data_failures=failure_streak,
                    data_health_note=self.data_health_note,
                )
                if failure_streak == 1 or failure_streak >= DATA_FAILURE_CRITICAL_COUNT:
                    self.log(
                        f"MARKET DATA {self.data_health}: {e}; {self.data_health_note}. "
                        "New entries/adjustments blocked; verify risk manually if Live."
                    )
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
                q = self.feed.fresh_quote(sym)
                if q:
                    row["bid"], row["ask"] = q["bid"], q["ask"]
        self.marks.update({k: v["mark"] for k, v in ch.items()})
        self.last_chain = ch
        if self.mode == "Paper Trade":
            record_paper_market_snapshot(self.spot, ch, self.s.get("expiry", ""))
        self.last_data_success = time.time()
        self.data_failures = 0
        self.data_health, self.data_health_note = "HEALTHY", "Market data updated successfully"
        self.s.update(
            data_health=self.data_health,
            data_failures=0,
            last_data_success=stamp(),
            data_health_note=self.data_health_note,
        )
        return rows, ch

    def close_all(self, reason):
        if self.s.get("exit_state") == "EXITING" or self.s.get("phase") == "closed":
            self.log("CLOSE ALL SKIPPED · exit already in progress or strategy closed")
            return
        self.s["exit_state"] = "EXITING"
        self.log(f"CLOSE ALL INITIATED · reason: {reason}")
        self.log("EXIT SEQUENCE · snapshot market data and reconcile open legs")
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

        stream_estimate = self.s.get("liquidation_net_pnl")
        if chain and stream_estimate is not None:
            try:
                rest_estimate = self.liquidation_net_pnl(chain)
                gap = float(stream_estimate) - rest_estimate
                if abs(gap) >= 25.0:
                    self.log(
                        f"PROTECTION GAP WARNING · last stream estimate {pnl_s(float(stream_estimate))}; "
                        f"fresh REST close estimate {pnl_s(rest_estimate)}; adverse estimate gap {pnl_s(gap)}. "
                        "Execution may be worse and floor is not guaranteed."
                    )
            except Exception as e:
                self.log(f"PROTECTION GAP CHECK UNAVAILABLE · {e}")

        ordered = sorted(self.open_legs(), key=lambda leg: 0 if leg["side"] == "S" else 1)
        for l in ordered:
            rem_lots = int(l.get("lots", 0) - l.get("closed_lots", 0))
            self.log(f"EXIT ACTION · {'SHORT' if l['side'] == 'S' else 'HEDGE'} leg {l['sym']} · closing remaining {rem_lots} lots")
            row = chain.get(l["sym"])
            if row is None and self.feed:
                q = self.feed.fresh_quote(l["sym"], max_age=WS_QUOTE_MAX_AGE_SECONDS)
                if q:
                    row = {"bid": q["bid"], "ask": q["ask"], "delta": float(l.get("delta_in") or 0)}
            if row is None:
                m = self.marks.get(l["sym"], l["entry"])
                if self.mode == "Live Trade":
                    self.s["exit_state"] = "RECONCILIATION_REQUIRED"
                    self.log(f"LIVE EXIT BLOCKED · no fresh quote for {l['sym']}; refusing stale-mark close price. Manual exchange verification required.")
                    raise OrderError(f"{l['sym']}: no fresh REST or WebSocket quote for close")
                row = {"bid": m, "ask": m, "delta": 0.0}
                self.log(f"PAPER EXIT PRICE WARNING · fallback mark used for {l['sym']} because no fresh quote available")
            self.close_leg(l, row, reason)

        remaining = self.open_legs()
        if remaining:
            self.s["reconciliation_status"] = "PARTIALLY_CLOSED"
            self.s["exit_state"] = "RECONCILIATION_REQUIRED"
            self.log(f"CLOSE RECONCILIATION: {len(remaining)} strategy leg(s) remain open; trade is NOT marked closed.")
            self.save_state()
            return
        if self.mode == "Live Trade":
            try:
                symbols = {l["sym"] for l in self.s.get("legs", [])}
                sizes = self._position_sizes_for_symbols(symbols)
                nonflat = {k: v for k, v in sizes.items() if v != 0}
                active = [
                    o for o in self._api_rows(self.client.active_orders())
                    if str(o.get("product_symbol") or o.get("symbol") or "") in symbols
                ]
                if nonflat or active:
                    self.s["reconciliation_status"] = "RECONCILIATION_REQUIRED"
                    self.s["exit_state"] = "RECONCILIATION_REQUIRED"
                    self.log(f"EXCHANGE FLAT CHECK FAILED · positions={nonflat} · active_orders={len(active)}. Trade remains unresolved.")
                    self.save_state()
                    return
            except Exception as exc:
                self.s["reconciliation_status"] = "POSITION_STATUS_UNKNOWN"
                self.s["exit_state"] = "RECONCILIATION_REQUIRED"
                self.log(f"EXCHANGE POSITION VERIFICATION FAILED · {exc}. Cannot mark Live trade closed.")
                self.save_state()
                return
        self.s["reconciliation_status"] = "POSITION_FLAT_CONFIRMED"
        self.s["exit_state"] = "POSITION_FLAT_CONFIRMED"
        self.log("POSITION FLAT CONFIRMED · strategy ledger and exchange positions are flat; no relevant active orders")
        self._finish(reason)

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
            self.log(
                f"EXCHANGE FEE RECONCILIATION · fees {pnl_s(-float(self.s['exchange_fees_total']))} · "
                f"net realised P&L {pnl_s(float(self.s['exchange_net_realized_pnl']))}"
            )
        elif self.mode == "Live Trade":
            self.log(
                "EXCHANGE FEE RECONCILIATION INCOMPLETE · one or more entry/exit commissions are unavailable; "
                "gross P&L is not represented as net P&L."
            )
        self.save_state()
        try:
            append_trade_to_excel(self)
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

    def manual_close(self, reason="Manual close all confirmed"):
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
            expected = {
                x["sym"]: (int(x.get("lots", 0)) - int(x.get("closed_lots", 0))) * (-1 if x.get("side") == "S" else 1)
                for x in self.open_legs()
            }
            actual = {
                str(x.get("product_symbol") or x.get("symbol") or ""): int(float(x.get("size") or 0))
                for x in snapshot.get("positions", [])
                if int(float(x.get("size") or 0)) != 0
            }
            if snapshot.get("position_identity_unknown") or snapshot.get("active_orders") or actual != expected:
                self.s.update(reconciliation_status="RECONCILIATION_REQUIRED", exit_state="RECONCILIATION_REQUIRED")
                self.save_state()
                self.log(
                    f"MANUAL LIVE CLOSE BLOCKED · bot expected {expected} · exchange actual {actual} · "
                    f"active BTC orders {len(snapshot.get('active_orders', []))}. Resolve mismatch directly before sending any close order."
                )
                return (
                    "Manual Live close blocked because bot state and exchange positions/orders do not match. "
                    "No closing order was sent; reconcile directly with Delta Exchange first."
                )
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
        self.save_state()
        return None

    def table(self):
        rows, unreal, booked = [], 0.0, 0.0
        for l in self.s["legs"]:
            p, closed = self.leg_pnl(l), l["exit"] is not None
            if not closed:
                unreal += p
            elif l["side"] == "S":
                booked += p
            q = l["lots"] * LOT_BTC
            rows.append({
                "Date": l["t_in"],
                "Contract": f"{l['side']} {l['kind']}-{l['strike']:.0f}",
                "Lot": l["lots"],
                "Delta In": f"{l['delta_in']:.2f}",
                "Entry Price": money(l["entry"] * q),
                "Delta Out": "-" if l["delta_out"] is None else f"{l['delta_out']:.2f}",
                "Exit Price": money(l["exit"] * q) if closed else "-",
                "Unrealised P&L": "-" if closed else pnl_s(p),
                "Realised P&L": pnl_s(p) if closed else "-",
                "Booked Profit": pnl_s(p) if closed and l["side"] == "S" else "-",
                "Straddle": f"YES {l['straddle'][-8:]}" if l["straddle"] else "NO",
                "Iron Fly": f"YES {l['fly'][-8:]}" if l["fly"] else "NO",
            })
        if rows:
            rows.append(
                {c: "" for c in COLUMNS}
                | {
                    "Date": "Total",
                    "Lot": None,
                    "Unrealised P&L": pnl_s(unreal),
                    "Realised P&L": pnl_s(self.s["final"]) if self.s["final"] is not None else "-",
                    "Booked Profit": pnl_s(booked),
                }
            )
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
        """Net realized P&L of every leg closed before Iron Fly conversion."""
        legs = self.s.get("legs", [])
        if self.s.get("fly"):
            return sum(
                self.realized_leg_pnl(l)
                for l in legs
                if l.get("phase_at_exit") == "strangle"
                or (l.get("phase_at_exit") is None and l.get("exit") is not None and not l.get("fly") and not l.get("straddle"))
            )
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
        return dict(
            xs=xs,
            c=c,
            max_profit=float(c.max()),
            max_loss=None if calls_net_short else float(c.min()),
            be=(roots[0], roots[-1]) if roots else None,
        )

    def excel_bytes(self):
        return build_excel_bytes(self)
