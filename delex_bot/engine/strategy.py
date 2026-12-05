"""Options strategy rules: Strangle entry, 3:1 adjustment, Straddle/Iron Fly conversion & protection."""

import time
import numpy as np

from ..config import (
    FLY_TRAIL_FRACTION,
    LOT_BTC,
    MAX_MATCH_DELTA,
    PROTECTION_FLOOR_EARLY_PCT,
    PROTECTION_LADDER,
    PROTECTION_MAX_BUFFER_USD,
    PROTECTION_MAX_EARLY_USD,
    PROTECTION_MIN_BUFFER_USD,
    PROTECTION_RISK_STOP_FRACTION,
    PROTECTION_SPREAD_MULTIPLIER,
    RATIO_LIMIT,
    STRADDLE_MAX,
    STRADDLE_MIN,
    STRANGLE_MAX_LOSS_FRACTION,
    STRANGLE_PROFIT_LOCK_FRACTION,
    STRANGLE_TAKE_PROFIT_FRACTION,
    TARGET_DELTA,
    TP_FRACTION,
    WS_QUOTE_MAX_AGE_SECONDS,
)
from ..utils import conversion_gate_passes, expiry_dt, now_ist, pnl_curve, pnl_s, stamp


class StrategyMixin:
    """Encapsulates Strangle entry, 3:1 adjustment, Conversion Gate, Iron Fly, and protection logic."""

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
        s["initial_strangle_max_profit"] = (anchor["bid"] + match["bid"]) * s["lots"] * LOT_BTC
        s["strangle_initial_credit"] = float(s["initial_strangle_max_profit"])
        s["overall_profit_target"] = STRANGLE_TAKE_PROFIT_FRACTION * float(s["initial_strangle_max_profit"])
        self.log(
            f"OVERALL PROFIT TARGET SET · {pnl_s(s['overall_profit_target'])} "
            f"({STRANGLE_TAKE_PROFIT_FRACTION:.0%} of initial Strangle max-profit reference) · target is not guaranteed"
        )
        s["strangle_loss_stop"] = -STRANGLE_MAX_LOSS_FRACTION * float(s["strangle_initial_credit"])
        self.log(
            f"STRANGLE RISK STOP SET · initial credit reference {pnl_s(s['strangle_initial_credit'])} · "
            f"stop {pnl_s(s['strangle_loss_stop'])} ({STRANGLE_MAX_LOSS_FRACTION:.0%} of credit) · not guaranteed"
        )
        s["phase"] = "strangle"
        self.save_state()

    def protection_buffer(self, chain=None):
        """Bounded spread allowance; never a trigger by itself when the floor is zero."""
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
            base_floor = arm if locked > 0 else max(0.0, arm * FLY_TRAIL_FRACTION)
            floor = max(locked, base_floor + max(0.0, peak - arm) * retain)
        total_allowance = 0.0
        trigger = None
        if floor > 0:
            spread_buffer = self.protection_buffer(chain)
            floor_allowance = min(PROTECTION_MAX_EARLY_USD, max(0.0, floor) * PROTECTION_FLOOR_EARLY_PCT)
            total_allowance = min(15.0, spread_buffer + floor_allowance)
            trigger = floor + total_allowance
        max_loss = max(0.0, float(s.get("fly_max_loss") or 0.0))
        risk_stop = -max_loss * PROTECTION_RISK_STOP_FRACTION if max_loss > 0 and not armed else None
        return {
            "peak": peak,
            "floor": floor,
            "trigger": trigger,
            "allowance": total_allowance,
            "armed": armed,
            "risk_stop": risk_stop,
            "net_mark": net_mark,
            "net_exec": net_exec,
        }

    def fast_protection_check(self):
        """Fast cached-stream check; only acts if every open leg has a fresh L1 quote."""
        if not self.open_legs() or self.s.get("phase") != "ironfly":
            return
        if not self.feed:
            self._record_protection_trace(
                "WEBSOCKET", "SKIPPED", quote_health="UNAVAILABLE",
                detail="No public option feed; REST monitor remains fallback",
            )
            return
        chain = dict(self.last_chain or {})
        for leg in self.open_legs():
            q = self.feed.fresh_quote(leg["sym"], max_age=WS_QUOTE_MAX_AGE_SECONDS)
            if not q or leg["sym"] not in chain:
                detail = f"Missing/stale quote for {leg['sym']}"
                self._record_protection_trace("WEBSOCKET", "SKIPPED", quote_health="STALE_OR_MISSING", detail=detail)
                if time.time() - self.last_protection_skip_log > 5:
                    self.log(f"PROTECTION CHECK SKIPPED · {detail}; REST monitor fallback required")
                    self.last_protection_skip_log = time.time()
                self.save_state()
                return
            row = dict(chain[leg["sym"]])
            row.update(bid=q["bid"], ask=q["ask"])
            chain[leg["sym"]] = row
        net_mark = self.net_pnl()
        net_exec = self.liquidation_net_pnl(chain)
        overall_target = float(self.s.get("overall_profit_target") or 0.0)
        if overall_target > 0 and net_exec >= overall_target and not self.s.get("protection_exit_latched", False):
            self.s["protection_exit_latched"] = True
            self.log(
                f"V1.10 OVERALL PROFIT TARGET EXIT · stream liquidation estimate {pnl_s(net_exec)} >= target {pnl_s(overall_target)}"
            )
            self.close_all(
                f"v1.10 overall profit target reached on stream ({pnl_s(net_exec)} >= {pnl_s(overall_target)}; 30% of initial reference)"
            )
            return
        state = self.protection_state(net_exec, net_mark, chain)
        self.s.update(
            fly_net_peak=state["peak"],
            active_profit_floor=state["floor"],
            protection_trigger=state["trigger"] or 0.0,
            protection_buffer=state["allowance"],
            mark_net_pnl=net_mark,
            liquidation_net_pnl=net_exec,
            stream_protection_checked=stamp(),
            stream_health="FRESH",
        )
        reason = None
        if not self.s.get("protection_exit_latched", False):
            if state["trigger"] is not None and net_exec <= state["trigger"]:
                reason = "profit floor trigger"
            elif state["risk_stop"] is not None and net_exec <= state["risk_stop"]:
                reason = "pre-arm risk stop"
        if not self.s.get("tp_armed", False) and net_exec >= float(self.s.get("tp", 0.0)):
            self.s["tp_armed"] = True
            self.s["fly_net_peak"] = max(state["peak"], net_exec)
            self.log(
                f"STREAM PROFIT ARM · liquidation net {pnl_s(net_exec)} reached arm {pnl_s(float(self.s.get('tp', 0.0)))}"
            )
        self._record_protection_trace(
            "WEBSOCKET",
            "EXIT_TRIGGERED" if reason else ("ARMED" if self.s.get("tp_armed") else "CHECKED"),
            net_exec,
            state["floor"],
            state["trigger"],
            "FRESH",
            f"{reason or 'No exit'}; allowance={state['allowance']:.4f}; risk_stop={state['risk_stop']}",
        )
        if reason:
            self.s["protection_exit_latched"] = True
            trig_val = state["trigger"] if state["trigger"] is not None else 0.0
            self.log(
                f"STREAM PROTECTION EXIT · {reason} · net {pnl_s(net_exec)}; "
                f"floor {pnl_s(state['floor'])}; trigger {pnl_s(trig_val)}; allowance {pnl_s(state['allowance'])}"
            )
            self.close_all(
                f"Stream {reason} (net {pnl_s(net_exec)}; protected floor {pnl_s(state['floor'])}; "
                f"trigger {pnl_s(trig_val)}; allowance {pnl_s(state['allowance'])})"
            )
            return
        self.save_state()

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
            target = float(s.get("initial_strangle_max_profit", 0.0)) * STRANGLE_TAKE_PROFIT_FRACTION
            current = self.liquidation_net_pnl(ch)
            loss_stop = s.get("strangle_loss_stop")
            if loss_stop is None:
                credit_ref = float(s.get("strangle_initial_credit", s.get("initial_strangle_max_profit", 0.0)) or 0.0)
                loss_stop = -STRANGLE_MAX_LOSS_FRACTION * credit_ref if credit_ref > 0 else None
                s["strangle_loss_stop"] = loss_stop
            if loss_stop is not None and current <= float(loss_stop):
                credit_disp = float(s.get("strangle_initial_credit", s.get("initial_strangle_max_profit", 0.0)) or 0.0)
                self.log(
                    f"STRANGLE MAX-LOSS EXIT · executable net {pnl_s(current)} <= stop {pnl_s(float(loss_stop))} · "
                    f"initial credit reference {pnl_s(credit_disp)}"
                )
                self.close_all(
                    f"Strangle max-loss stop ({pnl_s(current)} <= {pnl_s(float(loss_stop))}; "
                    f"{STRANGLE_MAX_LOSS_FRACTION:.0%} of initial credit reference)"
                )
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
                    self.check_straddle(shorts, rows, ch)
        else:
            net_mark = self.net_pnl()
            net_exec = self.liquidation_net_pnl(ch)
            overall_target = float(s.get("overall_profit_target") or 0.0)
            if overall_target > 0 and net_exec >= overall_target and not s.get("protection_exit_latched", False):
                s["protection_exit_latched"] = True
                self.log(
                    f"V1.10 OVERALL PROFIT TARGET EXIT · REST liquidation estimate {pnl_s(net_exec)} >= target {pnl_s(overall_target)}"
                )
                self.close_all(
                    f"v1.10 overall profit target reached ({pnl_s(net_exec)} >= {pnl_s(overall_target)}; 30% of initial reference)"
                )
                return
            state = self.protection_state(net_exec, net_mark, ch)
            s.update(
                fly_net_peak=state["peak"],
                active_profit_floor=state["floor"],
                protection_trigger=state["trigger"] or 0.0,
                protection_buffer=state["allowance"],
                mark_net_pnl=net_mark,
                liquidation_net_pnl=net_exec,
            )
            reason = None
            if not s.get("protection_exit_latched", False):
                if state["trigger"] is not None and net_exec <= state["trigger"]:
                    reason = "profit floor trigger"
                elif state["risk_stop"] is not None and net_exec <= state["risk_stop"]:
                    reason = "pre-arm risk stop"
            if not s.get("tp_armed", False) and net_exec >= float(s.get("tp", 0.0)):
                s["tp_armed"] = True
                s["fly_net_peak"] = max(state["peak"], net_exec)
                self.log(
                    f"REST PROFIT ARM · liquidation net {pnl_s(net_exec)} reached arm {pnl_s(float(s.get('tp', 0.0)))}"
                )
            self._record_protection_trace(
                "REST",
                "EXIT_TRIGGERED" if reason else ("ARMED" if s.get("tp_armed") else "CHECKED"),
                net_exec,
                state["floor"],
                state["trigger"],
                "FRESH",
                f"{reason or 'No exit'}; allowance={state['allowance']:.4f}; risk_stop={state['risk_stop']}",
            )
            if reason:
                s["protection_exit_latched"] = True
                trig_val = state["trigger"] if state["trigger"] is not None else 0.0
                self.close_all(
                    f"REST {reason} (net {pnl_s(net_exec)}; protected floor {pnl_s(state['floor'])}; "
                    f"trigger {pnl_s(trig_val)}; allowance {pnl_s(state['allowance'])})"
                )
                return
        self.save_state()

    def check_straddle(self, shorts, rows, ch):
        for l in shorts:
            if STRADDLE_MIN <= abs(ch[l["sym"]]["delta"]) <= STRADDLE_MAX:
                self.make_straddle(l, shorts, rows, ch)
                return True
        return False

    def adjust(self, shorts, rows, ch, ratio):
        self.last_adjust = time.time()
        cheap = min(shorts, key=lambda l: ch[l["sym"]]["mark"])
        rich = max(shorts, key=lambda l: ch[l["sym"]]["mark"])
        target = ch[rich["sym"]]["mark"]
        pool = [
            r for r in rows
            if r["kind"] == cheap["kind"]
            and abs(r["delta"]) <= MAX_MATCH_DELTA
            and (r["strike"] < cheap["strike"] if cheap["kind"] == "C" else r["strike"] > cheap["strike"])
        ]
        if not pool:
            return
        new = min(pool, key=lambda r: abs(r["bid"] - target))
        self.log(f"Premium Ratio {ratio:.1f} : 1 reached the {RATIO_LIMIT:.0f} : 1 limit - adjusting")
        self.close_leg(cheap, ch[cheap["sym"]], "3x Rule, Decayed strike")
        self.open_leg("S", new, "3x Rule : Premium matches the expensive strike")

    def make_straddle(self, anchor, shorts, rows, ch):
        """Convert only when the conservative projected conversion value preserves the floor."""
        K = anchor["strike"]
        other = next(l for l in shorts if l is not anchor)

        sum_prem = ch[anchor["sym"]]["mark"] + ch[other["sym"]]["mark"]
        calls = [r for r in rows if r["kind"] == "C"]
        puts = [r for r in rows if r["kind"] == "P"]
        if not calls or not puts:
            self.log("CONVERSION GATE BLOCKED · proposed call/put hedge contracts unavailable; keeping Strangle unchanged")
            return False
        hc = min(calls, key=lambda r: abs(r["strike"] - (K + sum_prem)))
        hp = min(puts, key=lambda r: abs(r["strike"] - (K - sum_prem)))

        nps = sum(
            self.realized_leg_pnl(l)
            for l in self.s["legs"]
            if l.get("phase_at_exit") == "strangle"
            or (l.get("phase_at_exit") is None and l.get("exit") is not None and not l.get("fly") and not l.get("straddle"))
        )
        locked_floor = max(0.0, nps * STRANGLE_PROFIT_LOCK_FRACTION)

        current_liquidation = self.liquidation_net_pnl(ch)
        wing_spread_cost = 0.0
        for wing in (hc, hp):
            bid = float(wing.get("bid") or 0.0)
            ask = float(wing.get("ask") or 0.0)
            wing_spread_cost += max(0.0, ask - bid) * int(self.s.get("lots") or 0) * LOT_BTC
        projected_conversion = current_liquidation - wing_spread_cost
        gate_pass = conversion_gate_passes(projected_conversion, locked_floor)
        gate_audit = {
            "time_ist": stamp(),
            "decision": "ALLOW" if gate_pass else "BLOCK_AND_CLOSE",
            "strangle_realized_pnl": round(float(nps), 4),
            "protected_floor": round(float(locked_floor), 4),
            "current_liquidation_pnl": round(float(current_liquidation), 4),
            "estimated_wing_spread_cost": round(float(wing_spread_cost), 4),
            "projected_conversion_pnl": round(float(projected_conversion), 4),
            "call_wing": hc.get("sym"),
            "put_wing": hp.get("sym"),
            "floor_preserved": bool(gate_pass),
            "detail": (
                "Projected liquidation estimate includes current executable close value "
                "and estimated long-wing spread cost; fees/slippage/market impact excluded."
            ),
        }
        self.s.setdefault("conversion_gate_audit", []).append(gate_audit)
        self.log(
            f"CONVERSION GATE · {gate_audit['decision']} · Strangle realized {pnl_s(nps)} · "
            f"protected floor {pnl_s(locked_floor)} · current liquidation {pnl_s(current_liquidation)} · "
            f"wing spread allowance {pnl_s(wing_spread_cost)} · projected conversion {pnl_s(projected_conversion)}"
        )
        self.save_state()
        if not gate_pass:
            reason = (
                f"Conversion gate failed: projected conversion P&L {pnl_s(projected_conversion)} "
                f"below protected floor {pnl_s(locked_floor)}; closing Strangle instead of entering Iron Fly"
            )
            self.log("CONVERSION GATE REJECTED · no Straddle replacement or Iron Fly hedge orders will be opened")
            self.close_all(reason)
            return False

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
        fly_be = [
            float(curve_x[i] - curve[i] * (curve_x[i + 1] - curve_x[i]) / (curve[i + 1] - curve[i]))
            for i in crossings
            if curve[i + 1] != curve[i]
        ]
        locked_floor = max(0.0, nps * STRANGLE_PROFIT_LOCK_FRACTION)
        arm_level = nps + TP_FRACTION * mp
        self.s.update(
            phase="ironfly",
            nps=nps,
            fly_max_profit=mp,
            fly_max_loss=ml,
            fly_breakeven=fly_be,
            sl=locked_floor,
            tp=arm_level,
            tp_armed=False,
            locked_strangle_floor=locked_floor,
            active_profit_floor=locked_floor,
            fly_net_peak=nps,
            protection_exit_latched=False,
            protection_trigger=locked_floor + PROTECTION_MIN_BUFFER_USD,
            protection_buffer=PROTECTION_MIN_BUFFER_USD,
        )
        conversion_net = self.liquidation_net_pnl(ch)
        conversion_audit = {
            "time_ist": stamp(),
            "phase": "STRANGLE_TO_IRON_FLY",
            "strangle_realized_pnl": round(float(nps), 4),
            "locked_floor": round(float(locked_floor), 4),
            "conversion_liquidation_pnl": round(float(conversion_net), 4),
            "floor_breached_at_conversion": bool(locked_floor > 0 and conversion_net < locked_floor),
            "profit_arm_level": round(float(arm_level), 4),
            "fly_max_profit": round(float(mp), 4),
            "fly_max_loss": round(float(ml), 4),
        }
        self.s.setdefault("phase_audit", []).append(conversion_audit)
        self.save_state()
        self.log(
            f"Iron fly formed at {K:.0f}; hedge strikes C {hc['strike']:.0f} / P {hp['strike']:.0f}; "
            f"max profit {pnl_s(mp)}, max loss {pnl_s(-ml)}"
        )
        self.log(
            f"Booked strangle profit {pnl_s(nps)}; protected floor {pnl_s(locked_floor)} (80% lock); "
            f"profit-floor arm {pnl_s(arm_level)}; profit trigger disabled until positive floor/arm; "
            f"pre-arm risk stop at 50% max-loss; trailing retention ladder 50/75/85/90%"
        )
        self.save_state()
        return True
