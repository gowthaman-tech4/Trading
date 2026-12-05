"""Paper quote-tape JSONL recorder and loader (read-only replay source)."""

import json

from ..config import PAPER_TAPE
from ..utils import now_ist


def record_paper_market_snapshot(spot, chain, expiry):
    """Append one timestamped public-market snapshot; never used by strategy decisions."""
    try:
        payload = {
            "schema": "delexcryptos.quote_tape.v1",
            "timestamp_ist": now_ist().isoformat(),
            "spot": float(spot),
            "expiry": str(expiry),
            "options": [
                {k: r.get(k) for k in ("sym", "kind", "strike", "delta", "bid", "ask", "mark", "oi", "volume") if k in r}
                for r in chain.values()
            ],
        }
        with open(PAPER_TAPE, "a", encoding="utf-8") as f:
            f.write(json.dumps(payload, ensure_ascii=False, default=str, separators=(",", ":")) + "\n")
    except Exception:
        # Recorder failure must never interrupt Paper strategy monitoring.
        pass


def load_quote_tape(uploaded):
    """Parse uploaded JSONL quote tape into a list of v1 snapshot dicts."""
    rows = []
    raw = uploaded.getvalue().decode("utf-8-sig", errors="replace")
    for line in raw.splitlines():
        if not line.strip():
            continue
        try:
            item = json.loads(line)
            if item.get("schema") == "delexcryptos.quote_tape.v1" and isinstance(item.get("options"), list):
                rows.append(item)
        except Exception:
            continue
    return rows
