"""Main Streamlit application shell (header, overview strip, Setup/Paper/Live/Backtest tabs)."""

import json
import os
import sys
import pandas as pd
import streamlit as st

from ..config import BOT_RELEASE, ENVIRONMENTS, PAPER_TAPE
from ..notifications import PUSH_ENABLED, PUSH_TOPIC, push_send, save_push_config, valid_push_topic
from ..storage import load_quote_tape
from ..utils import now_ist, pnl_s, stamp
from .components import creds_of, get_engine, tag_of
from .theme import THEME
from .trade_views import trade_tab


def run_app():
    """Render the DelexCryptOSBot Streamlit application."""
    st.set_page_config(page_title=f"DelexCryptOSBot {BOT_RELEASE} | Trading Terminal", page_icon="📈", layout="wide")
    st.markdown(THEME, unsafe_allow_html=True)

    paper, live = get_engine("Paper Trade"), get_engine("Live Trade")
    paper_status = "RUNNING" if paper.running() else ("READY" if paper.s.get("phase") == "closed" else paper.s.get("phase", "idle").upper())
    live_status = "RUNNING" if live.running() else ("READY" if live.s.get("phase") == "closed" else live.s.get("phase", "idle").upper())
    network_status = "CONNECTED" if paper.connected or live.connected else "NOT CONNECTED"
    now_label = f"{now_ist():%d %b %Y · %H:%M:%S} IST"

    st.markdown(
        f"<div class='brand-header'><div class='brand-mark'>D</div><div><div class='brand-name'>DELEXCRYPTOS</div>"
        f"<div class='brand-sub'>BTCUSD OPTIONS · DELTA EXCHANGE INDIA · AUTOMATED TRADING COCKPIT</div></div>"
        f"<div class='header-right'><span class='pill pill-green'>● PAPER · {paper_status}</span> &nbsp; "
        f"<span class='pill {'pill-red' if live.running() or live.s.get('phase') in ('strangle', 'ironfly') else 'pill-amber'}'>● LIVE · {live_status}</span>"
        f"<div class='header-time'>SYSTEM {network_status} · {now_label}</div></div></div>",
        unsafe_allow_html=True,
    )

    active_eng = live if live.s.get("phase") in ("strangle", "ironfly") or live.running() else paper
    active_mode = active_eng.mode
    active_phase = "READY · LAST TRADE CLOSED" if active_eng.s.get("phase") == "closed" else active_eng.s.get("phase", "idle").upper()
    active_pnl = pnl_s(active_eng.net_pnl()) if active_eng.s.get("legs") else pnl_s(float(active_eng.s.get("final") or 0))
    active_spot = f"{active_eng.spot:,.2f}" if active_eng.spot else "—"

    st.markdown(
        f"<div class='overview-strip'><div class='overview-tile'><div class='overview-label'>Monitoring Environment</div><div class='overview-value'>{active_mode}</div></div>"
        f"<div class='overview-tile'><div class='overview-label'>Trade State</div><div class='overview-value'>{active_phase}</div></div>"
        f"<div class='overview-tile'><div class='overview-label'>Current / Final P&amp;L</div><div class='overview-value'>{active_pnl}</div></div>"
        f"<div class='overview-tile'><div class='overview-label'>BTC Spot Reference</div><div class='overview-value'>{active_spot}</div></div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(f"<div class='subtle'>{BOT_RELEASE} · Live Reconciliation & Stabilisation · Frozen strategy rules</div>", unsafe_allow_html=True)

    backtest_enabled = "--backtest" in sys.argv
    tab_names = ["⚙️ System Setup", "🧪 Paper Trading", "🔴 Live Trading"]
    if backtest_enabled:
        tab_names.append("📊 Backtest")
    tab_objects = st.tabs(tab_names)
    tab_cfg, tab_paper, tab_live = tab_objects[:3]

    with tab_cfg:
        st.markdown("### Exchange & account configuration")
        st.caption("Configure public market-data access for Paper simulation or production authentication for Live trading.")
        st.markdown(
            "#### 📲 Mobile push notifications (ntfy)\n"
            "Install the ntfy app on Android/iPhone, subscribe to a long random topic, then enter the same topic below. "
            "Topic names are public; do not use a short or guessable name."
        )
        push_col1, push_col2 = st.columns([2, 1], gap="medium")
        with push_col1:
            push_topic_ui = st.text_input("Private ntfy topic name", value=PUSH_TOPIC, placeholder="e.g. delex-alerts-<long-random-string>", key="push_topic_cfg")
            push_enable_ui = st.checkbox("Enable push notifications", value=PUSH_ENABLED, key="push_enabled_cfg")
        with push_col2:
            st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            if st.button("Save push settings", use_container_width=True, key="push_save_cfg"):
                if push_enable_ui and not valid_push_topic(push_topic_ui):
                    st.error("Topic must be 8–128 characters using only letters, numbers, hyphens or underscores.")
                else:
                    err = save_push_config(push_topic_ui, push_enable_ui)
                    if err:
                        st.error(f"Could not save push settings: {err}")
                    else:
                        st.success("Push settings saved locally.")
            if st.button("Send test push", use_container_width=True, key="push_test_cfg"):
                if not valid_push_topic(push_topic_ui):
                    st.error("Enter a topic 8–128 characters long using letters, numbers, hyphens or underscores.")
                else:
                    push_send(
                        push_topic_ui.strip(),
                        "DelexCryptBot · Test notification",
                        f"Test push received from DelexCryptBot {BOT_RELEASE} at {stamp()} IST.",
                        4,
                        ["white_check_mark"],
                    )
                    st.info("Test request sent asynchronously. Check the ntfy app.")
        st.caption("Push alerts are best-effort and asynchronous. They never control or delay order placement, risk checks, or exits.")
        st.divider()

        config_left, config_right = st.columns([1.15, 1], gap="large")
        with config_left:
            with st.container(border=True):
                st.markdown("#### 🔌 Connect an environment")
                env_name = st.radio("Environment selection", list(ENVIRONMENTS), horizontal=False, key="cfg_env")
                env = ENVIRONMENTS[env_name]
                eng = paper if env["mode"] == "Paper Trade" else live
                tag = tag_of(eng)
                credentials = creds_of(tag)
                st.markdown(f"**API host**  \n`{env['url']}`")
                st.divider()
                if env["mode"] == "Paper Trade":
                    st.markdown("**Paper market data**")
                    st.success("No API key required. Public BTC spot and options data; All orders are simulated locally. No exchange orders.")
                    if st.button("Connect Paper market data", type="primary", use_container_width=True, key="paper_connect"):
                        err = eng.connect()
                        if err:
                            st.error(err)
                        else:
                            st.success("Public data connection is ready.")
                else:
                    st.markdown("**Live production credentials**")
                    st.warning("REAL PRODUCTION ORDERS. Use restricted API permissions and review account/IP restrictions.")
                    credentials["uid"] = st.text_input("User ID (optional)", value=credentials["uid"], key="cfg_live_uid")
                    credentials["key"] = st.text_input("API Key", value=credentials["key"], type="password", key="cfg_live_key")
                    credentials["sec"] = st.text_input("API Secret", value=credentials["sec"], type="password", key="cfg_live_sec")
                    if st.button("Authenticate Live connection", type="primary", use_container_width=True, key="live_connect"):
                        err = eng.connect(credentials["key"].strip(), credentials["sec"].strip())
                        if err:
                            st.error(err)
                        else:
                            st.success("Production authentication succeeded.")
                st.caption("Credentials remain session-only in the current UI; avoid running this on shared devices.")

        with config_right:
            with st.container(border=True):
                st.markdown("#### 📡 Connection overview")
                for item in (paper, live):
                    connected = item.connected
                    color = "pill-green" if connected else "pill-amber"
                    status = "CONNECTED" if connected else "OFFLINE"
                    phase = "Worker active" if item.running() else ("Open strategy saved" if item.s["phase"] in ("strangle", "ironfly") else "Worker stopped")
                    st.markdown(
                        f"<div style='display:flex;justify-content:space-between;align-items:center'><b>{item.mode}</b>"
                        f"<span class='pill {color}'>● {status}</span></div>",
                        unsafe_allow_html=True,
                    )
                    st.caption(f"{item.env_name} · {item.base_url}")
                    st.caption("Public feed / simulation" if item.mode == "Paper Trade" else "Production API / real-order mode")
                    if item.running():
                        st.success(phase)
                    elif item.s["phase"] in ("strangle", "ironfly"):
                        st.warning(phase)
                    else:
                        st.caption(phase)
                    st.divider()
                st.markdown("**Engine cadence**")
                st.caption("Strategy worker: 2 sec · Data warning 5 sec / critical 10 sec · IST.")
                st.caption("Paper and Live have separate local state and logs. Cross-mode open-position guard is enabled.")

    with tab_paper:
        trade_tab(paper)
    with tab_live:
        trade_tab(live)

    if backtest_enabled:
        with tab_objects[3]:
            st.markdown("### 📊 Backtest & Trade Replay")
            st.caption("Read-only research workspace. No exchange orders are sent from this tab.")
            replay_mode = st.radio("Workspace", ["Exact Trade Replay · recorded quotes", "Historical Backtest · date range"], horizontal=True, key="bt_mode")
            if replay_mode.startswith("Exact"):
                st.markdown("#### Recorded Paper quote tape")
                tape_upload = st.file_uploader("Load a recorded quote-tape JSONL file", type=["jsonl", "txt"], key="bt_tape_upload")
                if os.path.exists(PAPER_TAPE):
                    with open(PAPER_TAPE, "rb") as _f:
                        _local_bytes = _f.read()
                    st.download_button("⬇ Download current Paper quote tape", _local_bytes, "paper_market_tape.jsonl", "application/x-ndjson", key="bt_tape_download")
                    st.caption(f"Local recorder: {PAPER_TAPE} · {os.path.getsize(PAPER_TAPE):,} bytes")
                if tape_upload is not None:
                    tape_rows = load_quote_tape(tape_upload)
                    if tape_rows:
                        idx = st.slider("Replay snapshot", 0, len(tape_rows) - 1, 0, key="bt_snapshot_idx")
                        snap = tape_rows[idx]
                        k1, k2, k3 = st.columns(3)
                        k1.metric("Snapshot", f"{idx + 1:,} / {len(tape_rows):,}")
                        k2.metric("BTC Spot", f"{float(snap.get('spot') or 0):,.2f}")
                        k3.metric("Option contracts", f"{len(snap.get('options', [])):,}")
                        st.caption(f"Timestamp (IST): {snap.get('timestamp_ist', '—')} · Expiry: {snap.get('expiry', '—')}")
                        st.dataframe(pd.DataFrame(snap.get("options", [])), use_container_width=True, hide_index=True)
                        st.download_button("⬇ Download selected snapshot", json.dumps(snap, indent=2, default=str), f"quote_snapshot_{idx + 1}.json", "application/json", key="bt_snapshot_download")
                    else:
                        st.error("No valid v1 quote-tape snapshots found.")
                elif not os.path.exists(PAPER_TAPE):
                    st.warning("No Paper quote tape has been recorded yet.")
            else:
                st.markdown("#### Historical date-range backtest")
                st.warning("Not enabled in this release. Historical mode requires a historical option-chain provider.")
