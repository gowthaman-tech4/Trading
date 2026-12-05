"""Public ob_l1 WebSocket stream for spot and selected BTC options expiry chain."""

import json
import threading
import time
from datetime import datetime

from ..config import WS_PUBLIC_URL, WS_QUOTE_MAX_AGE_SECONDS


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
            import websocket  # noqa: F401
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
            ws.send(json.dumps({"type": "subscribe", "payload": {"channels": [{"name": "ob_l1", "symbols": symbols}]}}))

        def on_message(ws, message):
            try:
                msg = json.loads(message)
                if msg.get("type") == "ob_l1" and msg.get("sy"):
                    self.quotes[msg["sy"]] = {
                        "bid": float(msg.get("bp") or 0),
                        "ask": float(msg.get("ap") or 0),
                        "ts": time.time(),
                    }
                    self.last_message = time.time()
            except Exception as e:
                self.last_error = f"feed parse error: {e}"

        def on_error(ws, error):
            self.last_error = str(error)

        def on_close(ws, code, message):
            self.last_error = f"socket closed {code}: {message}"

        while not self.stop_event.is_set():
            try:
                self.ws = websocket.WebSocketApp(
                    WS_PUBLIC_URL,
                    on_open=on_open,
                    on_message=on_message,
                    on_error=on_error,
                    on_close=on_close,
                )
                self.ws.run_forever(ping_interval=25, ping_timeout=5)
            except Exception as e:
                self.last_error = str(e)
            if not self.stop_event.wait(4):
                continue

    def fresh_quote(self, symbol, max_age=WS_QUOTE_MAX_AGE_SECONDS):
        q = self.quotes.get(symbol)
        if q and time.time() - q.get("ts", 0) <= max_age and q.get("bid", 0) > 0 and q.get("ask", 0) > 0:
            return q
        return None

    def stop(self):
        self.stop_event.set()
        try:
            if self.ws:
                self.ws.close()
        except Exception:
            pass
