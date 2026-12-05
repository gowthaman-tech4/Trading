"""Starlette + Uvicorn web server powering the custom HTML/CSS/JS frontend with delex_bot.

Run:
    python web_app.py
    # or:
    python -m uvicorn web_app:app --host 127.0.0.1 --port 8000
"""

import os
from datetime import datetime
import uvicorn
from starlette.applications import Starlette
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Route

from delex_bot.config import (
    BASE_DIR,
    BOT_RELEASE,
    LIVE_MAX_LOTS,
    LIVE_TRADING_ENABLED,
    PUBLIC_MARKET_URL,
    WS_QUOTE_MAX_AGE_SECONDS,
)
from delex_bot.engine import Engine
from delex_bot.exchange import Delta
from delex_bot.notifications import (
    load_push_config,
    push_send,
    save_push_config,
    valid_push_topic,
)
from delex_bot.utils import default_expiry, stamp

# Singleton engines matching Paper Trade and Live Trade
ENGINES = {
    "Paper Trade": Engine("Paper Trade"),
    "Live Trade": Engine("Live Trade"),
}


def _resolve_mode(raw_mode: str) -> str:
    m = (raw_mode or "paper").strip().lower()
    return "Live Trade" if m in ("live", "live trade") else "Paper Trade"


def _parse_expiry_date(raw_date: str):
    if not raw_date:
        return default_expiry()
    cleaned = raw_date.strip().replace(" ", "")
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(cleaned, fmt).date()
        except ValueError:
            continue
    return default_expiry()


NO_CACHE = {"Cache-Control": "no-store, no-cache, must-revalidate, max-age=0"}


async def serve_index(request):
    return FileResponse(os.path.join(BASE_DIR, "index.html"), headers=NO_CACHE)


async def serve_css(request):
    return FileResponse(os.path.join(BASE_DIR, "styles.css"), media_type="text/css", headers=NO_CACHE)


async def serve_tailwind(request):
    return FileResponse(os.path.join(BASE_DIR, "tailwind.css"), media_type="text/css", headers=NO_CACHE)


async def serve_js(request):
    return FileResponse(os.path.join(BASE_DIR, "app.js"), media_type="application/javascript", headers=NO_CACHE)


async def api_status(request):
    mode = _resolve_mode(request.query_params.get("mode", "paper"))
    eng = ENGINES[mode]
    s = dict(eng.s)

    health, age, failures = eng.data_health_snapshot()
    net_pnl = eng.net_pnl() if s.get("legs") else float(s.get("final") or 0.0)
    liq_pnl = eng.liquidation_net_pnl() if eng.open_legs() else net_pnl

    analysis = None
    try:
        raw_analysis = eng.analysis()
        if raw_analysis:
            # Downsample curve to 120 points for fast JSON transfer
            xs = raw_analysis["xs"]
            c = raw_analysis["c"]
            step = max(1, len(xs) // 120)
            analysis = {
                "xs": [round(float(x), 2) for x in xs[::step]],
                "c": [round(float(v), 4) for v in c[::step]],
                "max_profit": round(float(raw_analysis["max_profit"]), 4),
                "max_loss": None if raw_analysis["max_loss"] is None else round(float(raw_analysis["max_loss"]), 4),
                "be": [round(float(b), 2) for b in raw_analysis["be"]] if raw_analysis.get("be") else [],
            }
    except Exception:
        analysis = None

    # Trade table rows (excluding Total summary row)
    df = eng.table()
    records = df.to_dict("records") if not df.empty else []
    trade_rows = [r for r in records if r.get("Date") != "Total"]

    # WebSocket feed status
    ws_state = "UNAVAILABLE"
    ws_age = None
    if eng.feed and eng.feed.enabled:
        if eng.feed.last_message:
            import time
            ws_age = round(max(0.0, time.time() - eng.feed.last_message), 1)
            ws_connected = bool(eng.feed.ws and getattr(eng.feed.ws, "sock", None) and getattr(eng.feed.ws.sock, "connected", False))
            ws_state = "FRESH" if ws_connected and ws_age <= WS_QUOTE_MAX_AGE_SECONDS else ("STALE" if ws_connected else "DISCONNECTED")
        else:
            ws_state = "WAITING"

    # Live wallet & exchange snapshot (non-blocking cached up to 5s)
    wallet = None
    exchange_snap = None
    if mode == "Live Trade" and eng.connected:
        wallet = eng.refresh_wallet_snapshot()
        snap = eng.refresh_exchange_snapshot()
        if snap:
            positions = [x for x in snap.get("positions", []) if int(float(x.get("size") or 0)) != 0]
            exchange_snap = {
                "position_count": snap.get("position_count", 0),
                "active_order_count": snap.get("active_order_count", 0),
                "position_identity_unknown": snap.get("position_identity_unknown", False),
                "positions": [
                    {
                        "symbol": x.get("product_symbol") or x.get("symbol"),
                        "size": x.get("size"),
                        "entry_price": x.get("entry_price"),
                        "mark_price": x.get("mark_price"),
                        "unrealized_pnl": x.get("unrealized_pnl"),
                    }
                    for x in positions
                ],
                "active_orders": [
                    {
                        "id": x.get("id") or x.get("order_id"),
                        "symbol": x.get("product_symbol") or x.get("symbol"),
                        "side": x.get("side"),
                        "size": x.get("size"),
                        "state": x.get("state"),
                    }
                    for x in snap.get("active_orders", [])
                ],
            }

    push_topic, push_enabled = load_push_config()

    return JSONResponse({
        "mode": mode,
        "connected": eng.connected,
        "running": eng.running(),
        "bot_release": BOT_RELEASE,
        "live_trading_enabled": LIVE_TRADING_ENABLED,
        "live_max_lots": LIVE_MAX_LOTS,
        "spot": round(float(eng.spot or 0.0), 2),
        "ratio": round(float(eng.ratio()), 2) if eng.ratio() is not None else None,
        "net_pnl": round(float(net_pnl), 4),
        "liquidation_pnl": round(float(liq_pnl), 4),
        "booked_strangle_profit": round(float(eng.booked_strangle_profit()), 4),
        "data_health": health,
        "data_age": round(age, 1) if age < 999999 else None,
        "data_failures": failures,
        "data_health_note": eng.data_health_note,
        "ws_state": ws_state,
        "ws_age": ws_age,
        "state": {
            "phase": s.get("phase", "idle"),
            "expiry": s.get("expiry", ""),
            "lots": s.get("lots", 10),
            "straddle": s.get("straddle", ""),
            "fly": s.get("fly", ""),
            "nps": s.get("nps"),
            "sl": s.get("sl"),
            "tp": s.get("tp"),
            "tp_armed": s.get("tp_armed", False),
            "fly_max_profit": s.get("fly_max_profit"),
            "fly_max_loss": s.get("fly_max_loss"),
            "fly_breakeven": s.get("fly_breakeven", []),
            "active_profit_floor": s.get("active_profit_floor", 0.0),
            "protection_trigger": s.get("protection_trigger", 0.0),
            "protection_buffer": s.get("protection_buffer", 0.0),
            "fly_net_peak": s.get("fly_net_peak", 0.0),
            "overall_profit_target": s.get("overall_profit_target"),
            "strangle_loss_stop": s.get("strangle_loss_stop"),
            "initial_strangle_max_profit": s.get("initial_strangle_max_profit"),
            "final": s.get("final"),
            "reconciliation_status": s.get("reconciliation_status", "IDLE"),
            "exit_state": s.get("exit_state", "IDLE"),
        },
        "analysis": analysis,
        "table": trade_rows,
        "logs": eng.sets[:10],
        "wallet": wallet,
        "wallet_status": eng.wallet_api_status,
        "wallet_error": eng.wallet_api_error,
        "exchange_snapshot": exchange_snap,
        "push": {"topic": push_topic, "enabled": push_enabled},
    })


async def api_market(request):
    """Fetch live public BTCUSD ticker from Delta Exchange India via backend (no browser CORS)."""
    import time
    t0 = time.perf_counter()
    try:
        client = Delta("", "", PUBLIC_MARKET_URL)
        ticker = client._req("GET", "/v2/tickers/BTCUSD")["result"]
        latency_ms = max(1, round((time.perf_counter() - t0) * 1000))
        spot = float(ticker.get("spot_price") or ticker.get("mark_price") or 0)
        mark = float(ticker.get("mark_price") or spot)
        vol = float(ticker.get("volume") or 0)
        # Update Paper engine spot display if idle
        if not ENGINES["Paper Trade"].running() and spot > 0:
            ENGINES["Paper Trade"].spot = spot
        return JSONResponse({
            "ok": True,
            "spot": round(spot, 2),
            "mark": round(mark, 2),
            "volume_24h": f"${vol / 1_000_000:.1f}M" if vol else "—",
            "latency_ms": latency_ms,
        })
    except Exception as exc:
        return JSONResponse({"ok": False, "error": str(exc)}, status_code=502)


async def api_connect(request):
    body = await request.json()
    mode = _resolve_mode(body.get("mode", "paper"))
    eng = ENGINES[mode]
    key = (body.get("key") or "").strip()
    secret = (body.get("secret") or "").strip()
    err = eng.connect(key, secret)
    if err:
        return JSONResponse({"ok": False, "error": err, "connected": eng.connected}, status_code=400)
    try:
        if eng.client and not eng.spot:
            eng.spot = eng.client.spot()
    except Exception:
        pass
    return JSONResponse({"ok": True, "connected": eng.connected, "spot": round(float(eng.spot or 0), 2)})


async def api_refresh_exchange(request):
    eng = ENGINES["Live Trade"]
    if not eng.connected:
        return JSONResponse({"ok": False, "error": "Live account is not connected."}, status_code=400)
    eng.refresh_wallet_snapshot(force=True)
    snap = eng.refresh_exchange_snapshot(force=True)
    if snap is None:
        return JSONResponse({"ok": False, "error": eng.exchange_snapshot_error or "Exchange snapshot failed"}, status_code=502)
    return JSONResponse({"ok": True})


async def api_start(request):
    body = await request.json()
    mode = _resolve_mode(body.get("mode", "paper"))
    eng = ENGINES[mode]
    lots = int(body.get("lots") or 10)
    exp_date = _parse_expiry_date(body.get("expiry", ""))

    # Auto-connect Paper mode if not yet connected
    if not eng.connected and mode == "Paper Trade":
        err = eng.connect()
        if err:
            return JSONResponse({"ok": False, "error": err}, status_code=400)

    err = eng.start(lots, exp_date)
    if err:
        return JSONResponse({"ok": False, "error": err}, status_code=400)
    return JSONResponse({"ok": True, "running": eng.running()})


async def api_stop(request):
    body = await request.json()
    mode = _resolve_mode(body.get("mode", "paper"))
    eng = ENGINES[mode]
    reason = body.get("reason") or "Stop Bot confirmed"
    err = eng.manual_close(reason)
    if err:
        return JSONResponse({"ok": False, "error": err}, status_code=400)
    return JSONResponse({"ok": True})


async def api_close_all(request):
    body = await request.json()
    mode = _resolve_mode(body.get("mode", "paper"))
    eng = ENGINES[mode]
    reason = body.get("reason") or "Close All Positions confirmed"
    err = eng.manual_close(reason)
    if err:
        return JSONResponse({"ok": False, "error": err}, status_code=400)
    return JSONResponse({"ok": True})


async def api_excel(request):
    mode = _resolve_mode(request.query_params.get("mode", "paper"))
    eng = ENGINES[mode]
    data = eng.excel_bytes()
    filename = os.path.basename(eng.trade_xlsx)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


async def api_push(request):
    body = await request.json()
    topic = (body.get("topic") or "").strip()
    enabled = bool(body.get("enabled", False))
    send_test = bool(body.get("test", False))
    if (enabled or send_test) and not valid_push_topic(topic):
        return JSONResponse(
            {"ok": False, "error": "Topic must be 8–128 characters using letters, numbers, hyphens, or underscores."},
            status_code=400,
        )
    if send_test:
        push_send(
            topic,
            "DelexCryptBot · Test notification",
            f"Test push received from DelexCryptBot {BOT_RELEASE} at {stamp()} IST.",
            4,
            ["white_check_mark"],
        )
        return JSONResponse({"ok": True, "message": "Test push sent asynchronously."})
    err = save_push_config(topic, enabled)
    if err:
        return JSONResponse({"ok": False, "error": err}, status_code=500)
    return JSONResponse({"ok": True, "message": "Push settings saved locally."})


routes = [
    Route("/", serve_index),
    Route("/styles.css", serve_css),
    Route("/tailwind.css", serve_tailwind),
    Route("/app.js", serve_js),
    Route("/api/status", api_status, methods=["GET"]),
    Route("/api/market", api_market, methods=["GET"]),
    Route("/api/connect", api_connect, methods=["POST"]),
    Route("/api/refresh-exchange", api_refresh_exchange, methods=["POST"]),
    Route("/api/start", api_start, methods=["POST"]),
    Route("/api/stop", api_stop, methods=["POST"]),
    Route("/api/close-all", api_close_all, methods=["POST"]),
    Route("/api/excel", api_excel, methods=["GET"]),
    Route("/api/push", api_push, methods=["POST"]),
]

app = Starlette(debug=False, routes=routes)

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
