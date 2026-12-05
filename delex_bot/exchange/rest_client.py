"""Delta Exchange India REST API client."""

import hashlib
import hmac
import json
import time
import requests

from ..config import PRODUCTION_URL, REQUEST_TIMEOUT


class OrderError(Exception):
    """Raised when an order acknowledgement, fill, or reconciliation fails."""


class Delta:
    """Persistent-session REST client for Delta Exchange India v2 API."""

    def __init__(self, key="", secret="", base_url=PRODUCTION_URL):
        self.key = key
        self.secret = secret
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "delex-crypt-os-bot",
        })

    def _req(self, method, path, params=None, body=None, auth=False):
        qs = "?" + "&".join(f"{k}={v}" for k, v in params.items()) if params else ""
        payload = json.dumps(body) if body else ""
        h = {}
        if auth:
            ts = str(int(time.time()))
            sig = hmac.new(
                self.secret.encode(),
                (method + ts + path + qs + payload).encode(),
                hashlib.sha256,
            ).hexdigest()
            h.update({"api-key": self.key, "timestamp": ts, "signature": sig})
        r = self.session.request(
            method,
            self.base_url + path + qs,
            data=payload or None,
            headers=h,
            timeout=REQUEST_TIMEOUT,
        )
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
        raw = self._req(
            "GET",
            "/v2/tickers",
            {
                "contract_types": "call_options,put_options",
                "underlying_asset_symbols": "BTC",
                "expiry_date": expiry,
            },
        )["result"]
        rows = []
        for t in raw:
            g, q, sym = t.get("greeks") or {}, t.get("quotes") or {}, t["symbol"]
            if g.get("delta") is None or sym[0] not in "CP":
                continue
            mark = float(t["mark_price"])
            rows.append(dict(
                sym=sym,
                kind=sym[0],
                strike=float(sym.split("-")[2]),
                delta=float(g["delta"]),
                mark=mark,
                bid=float(q.get("best_bid") or 0) or mark,
                ask=float(q.get("best_ask") or 0) or mark,
            ))
        return rows

    def order(self, symbol, side, lots, price, reduce_only=False):
        return self._req(
            "POST",
            "/v2/orders",
            body={
                "product_symbol": symbol,
                "size": int(lots),
                "side": side,
                "order_type": "limit_order",
                "limit_price": str(round(price, 1)),
                "time_in_force": "gtc",
                "reduce_only": bool(reduce_only),
            },
            auth=True,
        )

    def order_status(self, order_id):
        return self._req("GET", f"/v2/orders/{order_id}", auth=True)

    def cancel_order(self, order_id):
        return self._req("DELETE", f"/v2/orders/{order_id}", auth=True)

    def active_orders(self, page_size=50):
        return self._req("GET", "/v2/orders", {"page_size": min(50, int(page_size))}, auth=True)

    def order_history(self, page_size=50, after=None):
        """Cursor-paginated order history (page_size capped at 50)."""
        params = {"page_size": min(50, int(page_size))}
        if after:
            params["after"] = after
        return self._req("GET", "/v2/orders/history", params, auth=True)

    def positions(self, underlying="BTC"):
        """Real-time position endpoint (authoritative for flat/non-flat checks)."""
        return self._req("GET", "/v2/positions", {"underlying_asset_symbol": underlying}, auth=True)

    def positions_margined(self):
        """Richer option P&L/margin fields (may lag /v2/positions by up to 10s)."""
        return self._req("GET", "/v2/positions/margined", {"contract_types": "call_options,put_options"}, auth=True)
