"""Live order reconciliation, position snapshots, and wallet telemetry."""

import time

from ..exchange import OrderError
from ..utils import now_ist


class ReconciliationMixin:
    """Provides exchange snapshot, wallet balance, and multi-source order reconciliation."""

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
        raw = (
            order.get("average_fill_price")
            or order.get("avg_fill_price")
            or order.get("average_price")
            or order.get("fill_price")
        )
        try:
            avg = float(raw) if raw not in (None, "") else None
        except (TypeError, ValueError):
            avg = None
        fee_raw = order.get("paid_commission") or order.get("commission")
        try:
            fee = float(fee_raw) if fee_raw not in (None, "") else None
        except (TypeError, ValueError):
            fee = None
        return {
            "state": state,
            "size": size,
            "filled": filled,
            "unfilled": max(0, size - filled),
            "avg_price": avg,
            "commission": fee,
        }

    def _lookup_order_reconciled(self, order_id, initial=None):
        """Compare all available records; terminal history beats stale direct 'open' status."""
        candidates, errors = [], []

        def add(payload, source):
            candidate = payload.get("result", payload) if isinstance(payload, dict) else payload
            if isinstance(candidate, list):
                for item in candidate:
                    add(item, source)
                return
            if not isinstance(candidate, dict) or not candidate:
                return
            candidate_id = candidate.get("id") or candidate.get("order_id")
            if candidate_id is not None and str(candidate_id) == str(order_id):
                candidates.append((candidate, source))

        if isinstance(initial, dict):
            add(initial, "ACK")
        for method, source in (("order_status", "DIRECT_STATUS"), ("active_orders", "ACTIVE_ORDERS")):
            try:
                payload = getattr(self.client, method)(order_id) if method == "order_status" else getattr(self.client, method)()
                add(payload, source)
            except Exception as exc:
                errors.append(f"{source.lower()}: {exc}")
        try:
            history_payload = self.client.order_history()
            add(history_payload, "ORDER_HISTORY")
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
            raise OrderError(
                f"order {order_id} not yet reconciled ({'; '.join(errors) or 'not found in exchange responses'})"
            )

        terminal = {"closed", "cancelled", "rejected", "expired"}

        def rank(item):
            order, source = item
            d = self._order_fill_details(order)
            score = 1000 if d["state"] in terminal else 0
            if d["filled"] > 0:
                score += 200 + min(d["filled"], 100000) / 100000
            if d["avg_price"] is not None:
                score += 50
            score += {"ORDER_HISTORY": 30, "ACTIVE_ORDERS": 20, "DIRECT_STATUS": 10}.get(source, 0)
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
                rich_by_symbol = {
                    str(x.get("product_symbol") or x.get("symbol") or ""): x
                    for x in rich
                    if str(x.get("product_symbol") or x.get("symbol") or "").upper().startswith(("C-BTC-", "P-BTC-"))
                }
            except Exception:
                rich_by_symbol = {}
            positions = []
            unknown_nonflat = []
            for row in basic:
                sym = str(row.get("product_symbol") or row.get("symbol") or row.get("contract_symbol") or "")
                item = dict(row)
                if sym in rich_by_symbol:
                    item.update(rich_by_symbol[sym])
                if sym:
                    positions.append(item)
                elif int(float(row.get("size") or row.get("position_size") or 0)) != 0:
                    unknown_nonflat.append(item)
            if unknown_nonflat:
                known = {str(x.get("product_symbol") or x.get("symbol") or "") for x in positions}
                for item in rich_by_symbol.values():
                    sym = str(item.get("product_symbol") or item.get("symbol") or "")
                    if sym and sym not in known:
                        positions.append(dict(item))
            active_all = self._api_rows(self.client.active_orders())
            active = [
                x for x in active_all
                if str(x.get("product_symbol") or x.get("symbol") or "").upper().startswith(("C-BTC-", "P-BTC-", "BTCUSD"))
            ]
            self.exchange_snapshot = {
                "positions": positions,
                "active_orders": active,
                "position_count": sum(1 for x in positions if int(float(x.get("size") or 0)) != 0),
                "active_order_count": len(active),
                "active_order_count_all": len(active_all),
                "position_identity_unknown": bool(unknown_nonflat),
                "unknown_position_rows": unknown_nonflat,
            }
            self.exchange_snapshot_at = now_ist()
            self.exchange_snapshot_error = ""
            self.s["exchange_snapshot_at"] = self.exchange_snapshot_at.strftime("%Y-%m-%d %H:%M:%S IST")
            self.s["exchange_snapshot_position_count"] = self.exchange_snapshot["position_count"]
            self.s["exchange_snapshot_active_order_count"] = len(active)
            if self.s.get("phase") in ("strangle", "ironfly"):
                expected = {
                    x["sym"]: (int(x.get("lots", 0)) - int(x.get("closed_lots", 0))) * (-1 if x.get("side") == "S" else 1)
                    for x in self.open_legs()
                }
                actual = {
                    str(x.get("product_symbol") or x.get("symbol") or ""): int(float(x.get("size") or 0))
                    for x in positions
                    if int(float(x.get("size") or 0)) != 0
                }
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
        payload = self.client.positions("BTC")
        rows = self._api_rows(payload)
        sizes = {sym: 0 for sym in symbols}
        for row in rows:
            sym = str(row.get("product_symbol") or row.get("symbol") or row.get("contract_symbol") or "")
            raw = row.get("size", row.get("position_size", 0))
            try:
                row_size = int(float(raw or 0))
            except (TypeError, ValueError):
                raise OrderError(f"Invalid position size returned for {sym or 'unknown contract'}: {raw!r}")
            if not sym and row_size != 0:
                raise OrderError(
                    f"Exchange returned a nonzero BTC position without a contract symbol (size={row_size}); refusing to confirm flat."
                )
            if sym in sizes:
                sizes[sym] = row_size
        return sizes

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
