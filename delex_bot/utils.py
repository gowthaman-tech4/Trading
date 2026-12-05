"""Time, formatting, payoff math, and conversion-gate helper utilities."""

from datetime import datetime, time as dtime, timedelta
import numpy as np

from .config import IST, LOT_BTC


def now_ist():
    """Return current timezone-aware datetime in IST."""
    return datetime.now(IST)


def stamp():
    """Return compact IST timestamp string (YYYY-MM-DD:HH:MM:SS)."""
    return f"{now_ist():%Y-%m-%d:%H:%M:%S}"


def default_expiry():
    """Return 0-DTE date before 17:30 IST, otherwise next day's date."""
    n = now_ist()
    return n.date() if n.time() < dtime(17, 30) else n.date() + timedelta(days=1)


def effective_expiry(d):
    """Roll expiry forward by 1 day if past 17:30 IST on the same/earlier date."""
    n = now_ist()
    if d <= n.date() and n.time() >= dtime(17, 30):
        d = n.date() + timedelta(days=1)
    return d.strftime("%d-%m-%Y")


def expiry_dt(exp):
    """Parse DD-MM-YYYY expiry string into 17:30 IST datetime."""
    return datetime.strptime(exp, "%d-%m-%Y").replace(hour=17, minute=30, tzinfo=IST)


def money(v):
    """Format unsigned/signed dollar value as $X.XX or -$X.XX."""
    return f"-${abs(v):.2f}" if v < 0 else f"${v:.2f}"


def pnl_s(v):
    """Format P&L with explicit + or - sign."""
    return f"{'-' if v < 0 else '+'}${abs(v):.2f}"


def intrinsic(kind, K, S):
    """Compute option intrinsic value at spot S for strike K."""
    return np.maximum(S - K, 0) if kind == "C" else np.maximum(K - S, 0)


def pnl_curve(legs, booked, xs):
    """Compute expiry P&L array across spot prices xs."""
    tot = np.full(len(xs), float(booked))
    for l in legs:
        sign = -1 if l["side"] == "S" else 1
        tot += sign * (intrinsic(l["kind"], l["strike"], xs) - l["entry"]) * l["lots"] * LOT_BTC
    return tot


def conversion_gate_passes(projected_liquidation_pnl, protected_floor, tolerance=1e-9):
    """Strict conversion rule: projected executable P&L must preserve the floor."""
    return float(projected_liquidation_pnl) + float(tolerance) >= max(0.0, float(protected_floor))
