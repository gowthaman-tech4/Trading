"""Live and Paper trade cockpit views, protection telemetry, and exchange reconciliation."""

import time
import streamlit as st

from ..config import (
    BOT_RELEASE,
    LIVE_MAX_LOTS,
    LIVE_TRADING_ENABLED,
    PROTECTION_MIN_BUFFER_USD,
    RATIO_LIMIT,
    STRADDLE_MAX,
    STRADDLE_MIN,
    STRANGLE_MAX_LOSS_FRACTION,
    STRANGLE_TAKE_PROFIT_FRACTION,
    WS_QUOTE_MAX_AGE_SECONDS,
)
from ..utils import default_expiry, money, now_ist, pnl_s
from .components import confirm_close, confirm_stop, creds_of, excel_button, tag_of
from .theme import color_money_table, metric_card, value_class


def live_view(eng):
    """Dashboard showing conservative liquidation-based protection telemetry and ledger."""
    s, tag = eng.s, tag_of(eng)
    phase = s.get("phase", "idle")
    is_ironfly = phase == "ironfly" or (phase == "closed" and s.get("completed_phase") == "ironfly")
    strategy_name = "STRADDLE WITH HEDGE · IRON FLY" if is_ironfly else "STRANGLE"
    state_map = {
        "idle": "READY",
        "strangle": "STRANGLE · MONITORING",
        "ironfly": "IRON FLY · MONITORING",
        "closed": "CLOSED",
    }
    state = state_map.get(phase, phase.upper())
    analysis = eng.analysis()
    net = eng.net_pnl() if s.get("legs") else 0.0

    st.markdown(
        f"<div class='strategy-banner'><span class='strategy-icon'>{'🛡️' if is_ironfly else '⚖️'}</span>"
        f"<div><div class='strategy-kicker'>{strategy_name}</div>"
        f"<div class='strategy-sub'>{'Short straddle protected by call and put wings' if is_ironfly else 'Short Call & Put · Premium Balanced'}</div></div>"
        f"<span class='state-pill'>{state}</span></div>",
        unsafe_allow_html=True,
    )

    if s.get("initial_strangle_max_profit") is not None:
        ref_profit = float(s["initial_strangle_max_profit"])
        st.caption(
            f"Initial Strangle Max Profit reference: {pnl_s(ref_profit)} · v1.10 overall profit target: "
            f"{pnl_s(STRANGLE_TAKE_PROFIT_FRACTION * ref_profit)} ({STRANGLE_TAKE_PROFIT_FRACTION:.0%}) · "
            "Strangle auto-exit first; after Iron Fly conversion target remains active"
        )

    if analysis:
        max_profit, max_loss = analysis["max_profit"], analysis["max_loss"]
        max_loss_text = "Unlimited" if max_loss is None else pnl_s(max_loss)
        kpi = st.columns(5, gap="small")
        with kpi[0]:
            metric_card("BTC Spot", f"{eng.spot:,.2f}" if eng.spot else "—", "₿")
        with kpi[1]:
            metric_card("Max Profit", money(max_profit), "🏆")
        with kpi[2]:
            metric_card("Max Loss", max_loss_text, "⚠️")
        if is_ironfly:
            be = analysis.get("be")
            with kpi[3]:
                metric_card("Breakeven", " / ".join(f"{x:,.0f}" for x in be) if be else "—", "🎯")
            with kpi[4]:
                metric_card("Net SGL Booked", pnl_s(float(s.get("nps") or 0)), "💰")
        else:
            with kpi[3]:
                metric_card("Live P&L", pnl_s(net), "📊")
            with kpi[4]:
                metric_card("Profit Booked", pnl_s(eng.booked_strangle_profit()), "💰")
    else:
        kpi = st.columns(5, gap="small")
        with kpi[0]:
            metric_card("BTC Spot", f"{eng.spot:,.2f}" if eng.spot else "—", "₿")
        with kpi[1]:
            metric_card("Max Profit", money(float(s.get("fly_max_profit") or 0)) if is_ironfly else "—", "🏆")
        saved_loss = s.get("fly_max_loss")
        with kpi[2]:
            metric_card(
                "Max Loss",
                pnl_s(-float(saved_loss)) if is_ironfly and saved_loss is not None else ("Unlimited" if phase == "strangle" else "—"),
                "⚠️",
            )
        if is_ironfly:
            be = s.get("fly_breakeven") or []
            with kpi[3]:
                metric_card("Breakeven", " / ".join(f"{x:,.0f}" for x in be) if be else "—", "🎯")
            with kpi[4]:
                metric_card("Net SGL Booked", pnl_s(float(s.get("nps") or 0)), "💰")
        else:
            with kpi[3]:
                metric_card("Trade P&L", pnl_s(float(s.get("final") or net)), "📊")
            with kpi[4]:
                metric_card("Profit Booked", pnl_s(eng.booked_strangle_profit()), "💰")

    if is_ironfly:
        st.markdown("#### 🛡️ Profit protection command center")
        st.info(
            "V1.10 profit goal: exit all positions at an overall liquidation estimate of +30% of the initial Strangle max-profit reference. "
            "This target is checked after Iron Fly conversion too. Existing protection/risk exits may close earlier, and execution or outages "
            "can prevent achieving the target; this is not a guaranteed minimum profit."
        )
        mark_net = float(s.get("mark_net_pnl", net))
        exec_net = float(s.get("liquidation_net_pnl", eng.liquidation_net_pnl()))
        floor_val = float(s.get("active_profit_floor", s.get("sl") or 0.0))
        trigger_val = float(s.get("protection_trigger", floor_val + PROTECTION_MIN_BUFFER_USD))
        buffer_val = float(s.get("protection_buffer", PROTECTION_MIN_BUFFER_USD))
        peak_val = float(s.get("fly_net_peak", 0.0))
        health, age, failures = eng.data_health_snapshot()
        health_color = {"HEALTHY": "success", "DEGRADED": "warning", "CRITICAL": "error", "UNKNOWN": "info"}.get(health, "info")
        rest_note = (
            "No successful REST snapshot yet"
            if age >= 999999
            else ("Last successful REST snapshot is stale" if health in ("DEGRADED", "CRITICAL") else "Latest REST snapshot within freshness threshold")
        )
        st.markdown(f"**REST market data:** :{health_color}[{health}] · last success age {age:.1f}s · failures {failures} · {rest_note}")
        if phase in ("strangle", "ironfly") and health in ("DEGRADED", "CRITICAL"):
            st.error(
                "MARKET DATA OUTAGE / DEGRADED · Active position management may be delayed or unavailable. "
                "Verify open positions, orders, and risk directly on Delta Exchange."
            )
        if eng.mode == "Live Trade" and s.get("reconciliation_status") not in (None, "IDLE", "POSITION_FLAT_CONFIRMED", "POSITION_MATCH_CONFIRMED"):
            st.error(
                f"LIVE ORDER / POSITION RECONCILIATION: {s.get('reconciliation_status')} · "
                "Do not restart or assume flat. Verify open orders and positions directly on Delta Exchange."
            )
        feed = eng.feed
        if feed and feed.enabled and feed.last_message:
            stream_age = max(0.0, time.time() - feed.last_message)
            ws_connected = bool(feed.ws and getattr(feed.ws, "sock", None) and getattr(feed.ws.sock, "connected", False))
            stream_state = "FRESH" if ws_connected and stream_age <= WS_QUOTE_MAX_AGE_SECONDS else ("STALE" if ws_connected else "DISCONNECTED")
            st.caption(
                f"Public WebSocket ob_l1: {stream_state} · last message {stream_age:.1f}s ago · "
                f"socket {'connected' if ws_connected else 'closed'} · {feed.last_error or 'no recent error'}"
            )
        else:
            st.caption(
                f"Public WebSocket ob_l1: {'UNAVAILABLE' if not feed or not feed.enabled else 'WAITING'} · "
                f"REST protection fallback remains active · {feed.last_error if feed else 'not started'}"
            )
        pcols = st.columns(4, gap="small")
        with pcols[0]:
            metric_card("Booked Strangle / SGL", pnl_s(float(s.get("nps") or 0)), "💰")
        with pcols[1]:
            metric_card("Mark P&L", pnl_s(mark_net), "📊")
        with pcols[2]:
            metric_card("Liquidation P&L", pnl_s(exec_net), "⚡")
        with pcols[3]:
            metric_card("High-water peak", pnl_s(peak_val), "🏔️")
        qcols = st.columns(4, gap="small")
        with qcols[0]:
            metric_card("Protected floor", pnl_s(floor_val), "🛡️")
        with qcols[1]:
            metric_card("Early exit trigger", pnl_s(trigger_val), "🚨")
        with qcols[2]:
            metric_card("Spread buffer", pnl_s(buffer_val), "↔️")
        with qcols[3]:
            metric_card("Arm status", "ARMED" if s.get("tp_armed") else "WAITING", "🎯")
        st.progress(
            min(1.0, max(0.0, exec_net / max(1.0, trigger_val))),
            text=f"Liquidation estimate {pnl_s(exec_net)} · early trigger {pnl_s(trigger_val)}",
        )
        st.caption(
            f"V1.10 overall profit target: {pnl_s(float(s.get('overall_profit_target') or 0.0))} (30% of initial Strangle max-profit reference). "
            "Checked by fast stream and REST. Retention ladder: 50% baseline; 75% at $150, 85% at $250, and 90% at $400 peak milestones."
        )
        if health in ("DEGRADED", "CRITICAL"):
            st.warning(
                "Market-data health degraded. Engine blocks new strategy decisions until a fresh snapshot is available."
            )
    elif phase == "strangle":
        st.info(
            f"v1.10 Strangle Monitoring · 30% early profit target checked before adjustments/conversion · "
            f"Ratio {RATIO_LIMIT:.0f}:1 · Straddle Delta Range {STRADDLE_MIN:.0%}–{STRADDLE_MAX:.0%}."
        )
        credit_ref = float(s.get("strangle_initial_credit", s.get("initial_strangle_max_profit", 0.0)) or 0.0)
        loss_stop = s.get("strangle_loss_stop")
        if loss_stop is None and credit_ref > 0:
            loss_stop = -STRANGLE_MAX_LOSS_FRACTION * credit_ref
        st.warning(
            f"STRANGLE RISK STOP · {pnl_s(float(loss_stop)) if loss_stop is not None else 'Unavailable'} · "
            f"{STRANGLE_MAX_LOSS_FRACTION:.0%} of initial credit reference ({pnl_s(credit_ref)})."
        )

    st.markdown("#### 📊 Strategy Workspace")
    with st.container(border=True):
        st.markdown("**🧾 Position ledger**")
        hist = eng.table()
        if not hist.empty:
            st.dataframe(color_money_table(hist), hide_index=True, use_container_width=True, height=345)
            if is_ironfly:
                fly_pnl = net - float(s.get("nps") or 0)
                st.markdown(
                    f"<div class='profit-footer'><span>🛡️ POST-CONVERSION · STRADDLE + HEDGE</span>"
                    f"<strong class='{value_class(fly_pnl)}'>{pnl_s(fly_pnl)}</strong></div>",
                    unsafe_allow_html=True,
                )
            else:
                booked = eng.booked_strangle_profit()
                st.markdown(
                    f"<div class='profit-footer'><span>💰 BOOKED STRANGLE PROFIT</span>"
                    f"<strong class='{value_class(booked)}'>{pnl_s(booked)}</strong></div>",
                    unsafe_allow_html=True,
                )
        else:
            st.info("Trade ledger will populate after the first option legs are opened.")

    with st.expander("🗒️ Execution activity · latest 30 groups", expanded=False):
        if eng.sets:
            for item in eng.sets[:30]:
                st.markdown(f"**{item['heading']}**")
                st.code("\n".join(reversed(item["lines"])) or "—", language="text")
        else:
            st.caption("Activity will appear when the engine logs its first event.")


@st.fragment(run_every=3)
def trade_tab(eng):
    tag = tag_of(eng)
    s = eng.s
    if eng.mode == "Paper Trade":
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
            unsafe_allow_html=True,
        )
        if eng.mode == "Live Trade":
            if not LIVE_TRADING_ENABLED:
                st.error(
                    f"LIVE ORDER PLACEMENT LOCKED · {BOT_RELEASE} default safety setting. "
                    "Live account inspection and reduce-only manual closing remain available."
                )
            if s.get("exchange_net_realized_pnl") is not None:
                st.success(
                    f"Exchange fee-reconciled net realised P&L: {pnl_s(float(s['exchange_net_realized_pnl']))} · "
                    f"fees {pnl_s(-float(s.get('exchange_fees_total') or 0.0))}"
                )
            else:
                st.warning(
                    "Exchange net P&L is not yet fee-reconciled. The displayed trade result is gross strategy P&L; "
                    "verify order commissions on Delta Exchange."
                )
        st.markdown("#### Start a new trade")
        rc1, rc2, rc3 = st.columns([1, 1.25, 1.25], gap="medium")
        with rc1:
            restart_lots = st.number_input(
                "Lot quantity",
                min_value=10,
                max_value=LIVE_MAX_LOTS if eng.mode == "Live Trade" else 100000,
                value=10,
                step=10,
                key=f"{tag}_restart_lots",
            )
        with rc2:
            restart_exp = st.date_input(
                "Expiry",
                value=default_expiry(),
                min_value=now_ist().date(),
                format="DD/MM/YYYY",
                key=f"{tag}_restart_exp",
            )
        with rc3:
            st.markdown("<div class='control-button-offset'></div>", unsafe_allow_html=True)
            if st.button(
                "▶ Start New Trade",
                type="primary",
                use_container_width=True,
                disabled=(eng.mode == "Live Trade" and not LIVE_TRADING_ENABLED),
                key=f"{tag}_restart_start",
            ):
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
            with wallet_cols[0]:
                metric_card("Margin Available", fmt(wallet["available_balance"]), "💰")
            with wallet_cols[1]:
                metric_card("Order Margin Used", fmt(wallet["order_margin"]), "📑")
            with wallet_cols[2]:
                metric_card("Wallet Balance", fmt(wallet["balance"]), "🏦")
            with wallet_cols[3]:
                metric_card("Position Margin", fmt(wallet["position_margin"]), "🔒")
            last_ts = eng.wallet_last_success.strftime("%d-%b-%Y %H:%M:%S IST") if eng.wallet_last_success else "—"
            if eng.wallet_api_status == "CONNECTED · OK":
                st.caption(f"Last successful refresh: {last_ts} · Refresh interval: up to 5 seconds")
            else:
                st.warning(
                    f"Cached wallet data · Last successful refresh: {last_ts} · API status: {eng.wallet_api_status} · "
                    f"{eng.wallet_api_error or 'Connection not active'}"
                )
        else:
            wallet_cols = st.columns(4, gap="small")
            for c, label in zip(wallet_cols, ["Margin Available", "Order Margin Used", "Wallet Balance", "Position Margin"]):
                with c:
                    metric_card(label, "—", "⏳")
            st.caption(f"Last successful refresh: — · {eng.wallet_api_error or 'Connect Live account to retrieve wallet data.'}")
        st.caption(
            "Values are read-only from the authenticated wallet-balance API. 'Order Margin Used' is the API's order_margin field."
        )

        st.markdown("#### 🔎 Exchange Reconciliation · read-only")
        snap = eng.refresh_exchange_snapshot()
        if st.button("↻ Refresh exchange state", use_container_width=True, key=f"{tag}_exchange_refresh"):
            snap = eng.refresh_exchange_snapshot(force=True)
        if snap:
            positions = [x for x in snap.get("positions", []) if int(float(x.get("size") or 0)) != 0]
            active_orders = snap.get("active_orders", [])
            c1, c2, c3 = st.columns(3, gap="small")
            with c1:
                metric_card("Open BTC positions", str(len(positions)), "📌")
            with c2:
                metric_card("Active BTC orders", str(len(active_orders)), "🧾")
            with c3:
                ts = eng.exchange_snapshot_at.strftime("%d-%b-%Y %H:%M:%S IST") if eng.exchange_snapshot_at else "—"
                st.caption(f"Last successful exchange refresh: {ts}")
            if snap.get("position_identity_unknown"):
                st.error(
                    "EXCHANGE POSITION IDENTITY UNKNOWN · the real-time position endpoint returned a nonzero row without a contract symbol."
                )
            if positions:
                try:
                    exchange_unrealized = sum(float(x.get("unrealized_pnl") or 0) for x in positions if x.get("unrealized_pnl") not in (None, ""))
                    exchange_realized_open_positions = sum(float(x.get("realized_pnl") or 0) for x in positions if x.get("realized_pnl") not in (None, ""))
                    pnlc1, pnlc2 = st.columns(2)
                    with pnlc1:
                        metric_card("Exchange Unrealized P&L", pnl_s(exchange_unrealized), "📈")
                    with pnlc2:
                        metric_card("Exchange Realized P&L · open positions", pnl_s(exchange_realized_open_positions), "🧾")
                except (TypeError, ValueError):
                    st.caption("Exchange P&L roll-up unavailable: API returned a non-numeric field.")
                rows = [
                    {
                        "Contract": x.get("product_symbol") or x.get("symbol"),
                        "Size": x.get("size"),
                        "Entry Price": x.get("entry_price"),
                        "Mark Price": x.get("mark_price"),
                        "Unrealized P&L (exchange)": x.get("unrealized_pnl"),
                        "Realized P&L (exchange position)": x.get("realized_pnl"),
                        "Commission": x.get("commission"),
                    }
                    for x in positions
                ]
                st.dataframe(rows, hide_index=True, use_container_width=True)
            else:
                st.success("Exchange reports no open BTC positions in the latest snapshot.")
            if active_orders:
                rows = [
                    {
                        "Order ID": x.get("id") or x.get("order_id"),
                        "Contract": x.get("product_symbol") or x.get("symbol"),
                        "Side": x.get("side"),
                        "Size": x.get("size"),
                        "Filled": x.get("filled_size"),
                        "State": x.get("state"),
                    }
                    for x in active_orders
                ]
                st.dataframe(rows, hide_index=True, use_container_width=True)
            if eng.s.get("phase") in ("strangle", "ironfly"):
                expected = {
                    x["sym"]: (int(x.get("lots", 0)) - int(x.get("closed_lots", 0))) * (-1 if x.get("side") == "S" else 1)
                    for x in eng.open_legs()
                }
                actual = {
                    str(x.get("product_symbol") or x.get("symbol") or ""): int(float(x.get("size") or 0))
                    for x in positions
                }
                mismatch = {
                    sym: {"bot_expected": qty, "exchange_actual": actual.get(sym, 0)}
                    for sym, qty in expected.items()
                    if actual.get(sym, 0) != qty
                }
                if mismatch or active_orders:
                    eng.s.update(reconciliation_status="RECONCILIATION_REQUIRED", exit_state="RECONCILIATION_REQUIRED")
                    eng.save_state()
                    st.error(
                        f"BOT / EXCHANGE RECONCILIATION REQUIRED · position mismatch={mismatch} · active BTC orders={len(active_orders)}."
                    )
                else:
                    st.success("Open strategy-leg quantities match the exchange snapshot and no BTC orders are active.")
            st.caption("Exchange open-position P&L is not a complete closed-trade P&L or fee ledger.")
        else:
            st.error(f"Exchange snapshot unavailable: {eng.exchange_snapshot_error or 'No successful response'}. Do not assume the account is flat.")

    with st.container(border=True):
        st.markdown("#### 🎛️ Trade controls")
        live_confirmed = st.checkbox("I acknowledge and confirm that Live Trade can submit real orders", key="live_confirm") if eng.mode == "Live Trade" else True
        if eng.mode == "Live Trade":
            if not LIVE_TRADING_ENABLED:
                st.error(
                    f"LIVE ORDER PLACEMENT LOCKED · {BOT_RELEASE} default safety setting. "
                    "You can authenticate and inspect exchange positions/orders; reduce-only manual Close All remains available."
                )
            st.warning(f"{BOT_RELEASE} Live Trade limit: maximum {LIVE_MAX_LOTS} lots. This cap is a software guardrail.")
        if eng.s.get("phase") in ("strangle", "ironfly") and eng.data_health in ("DEGRADED", "CRITICAL"):
            st.error("ACTIVE TRADE WITH MARKET-DATA PROBLEM · Management and exits may be delayed.")
        lot_col, expiry_col, actions = st.columns([1, 1.35, 3.2], gap="medium")
        with lot_col:
            lots = st.number_input(
                "Order lot quantity",
                min_value=10,
                max_value=LIVE_MAX_LOTS if eng.mode == "Live Trade" else 100000,
                value=10,
                step=10,
                key=f"{tag}_lots",
            )
        with expiry_col:
            expd = st.date_input(
                "Expiry date",
                value=default_expiry(),
                min_value=now_ist().date(),
                format="DD/MM/YYYY",
                key=f"{tag}_exp",
            )
        with actions:
            st.markdown("<div style='height:27px'></div>", unsafe_allow_html=True)
            cstart, cstop, cexcel, cclose = st.columns(4, gap="small")
            with cstart:
                if st.button(
                    "▶ Start",
                    type="primary",
                    disabled=eng.running() or not live_confirmed or (eng.mode == "Live Trade" and not LIVE_TRADING_ENABLED),
                    use_container_width=True,
                    key=f"{tag}_start",
                ):
                    err = None
                    if not eng.connected:
                        if eng.mode == "Paper Trade":
                            err = eng.connect()
                        else:
                            credentials = creds_of(tag)
                            err = eng.connect(credentials["key"].strip(), credentials["sec"].strip())
                    err = err or eng.start(lots, expd)
                    if err:
                        st.error(err)
                    else:
                        st.rerun()
            with cstop:
                if st.button("■ Stop", disabled=not eng.running(), use_container_width=True, key=f"{tag}_stop"):
                    confirm_stop(eng)
            with cexcel:
                excel_button(eng)
            with cclose:
                if st.button("✖ Close All", use_container_width=True, key=f"{tag}_close"):
                    confirm_close(eng)
    live_view(eng)
