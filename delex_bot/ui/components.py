"""Shared Streamlit session helpers, Excel download fragment, and confirmation dialogs."""

import streamlit as st

from ..engine import Engine


@st.cache_resource
def get_engine(mode):
    return Engine(mode)


def tag_of(eng):
    return "paper" if eng.mode == "Paper Trade" else "live"


def creds_of(tag):
    """Only Live Trade credentials are stored in session_state; Paper Trade needs none."""
    return st.session_state.setdefault("creds", {}).setdefault(tag, {"uid": "", "key": "", "sec": ""})


def excel_button(eng, key_suffix=""):
    st.download_button(
        "⬇ Download Excel",
        eng.excel_bytes(),
        eng.trade_xlsx,
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        width="stretch",
        key=f"{tag_of(eng)}_xl{key_suffix}",
    )


@st.dialog("Stop bot and close open positions?")
def confirm_stop(eng):
    st.warning(
        "Yes stops the worker, closes every open position in this mode, and retains final booked P&L on the dashboard. "
        "Paper closes are simulated; Live closes send real production orders."
    )
    yes, no = st.columns(2)
    if yes.button("Yes — stop and close all", type="primary", use_container_width=True, key=f"{tag_of(eng)}_stop_yes"):
        err = eng.manual_close("Stop Bot confirmed")
        if err:
            st.error(err)
        else:
            st.success("Bot stopped. Positions closed and final P&L saved.")
        st.rerun()
    if no.button("No — continue trading", use_container_width=True, key=f"{tag_of(eng)}_stop_no"):
        st.rerun()


@st.dialog("Close all positions?")
def confirm_close(eng):
    st.warning(
        "This closes every open contract in the selected environment. Verify the selected account. "
        "Live Trade submits real closing orders."
    )
    yes, no = st.columns(2)
    if yes.button("Yes — close all positions", type="primary", use_container_width=True, key=f"{tag_of(eng)}_yes"):
        err = eng.manual_close("Close All Positions confirmed")
        if err:
            st.error(err)
        else:
            st.success("All positions closed. Final P&L retained on the dashboard.")
        st.rerun()
    if no.button("No — cancel", use_container_width=True, key=f"{tag_of(eng)}_no"):
        st.rerun()
