"""Atomic file persistence and initial engine state factory."""

import os
import threading
import time

_PERSIST_LOCK = threading.RLock()


def new_state():
    """Return a fresh idle engine state dictionary."""
    return {
        "phase": "idle",
        "mode": "",
        "expiry": "",
        "lots": 0,
        "legs": [],
        "final": None,
        "straddle": "",
        "fly": "",
        "nps": None,
        "sl": None,
        "tp": None,
        "fly_max_profit": None,
        "fly_max_loss": None,
        "fly_breakeven": [],
        "tp_armed": False,
        "completed_phase": "",
        "initial_strangle_max_profit": None,
        "locked_strangle_floor": 0.0,
        "active_profit_floor": 0.0,
        "fly_net_peak": 0.0,
        "protection_trigger": 0.0,
        "protection_buffer": 0.0,
        "data_health": "UNKNOWN",
        "data_failures": 0,
        "last_data_success": None,
        "data_health_note": "No market data yet",
        "trade_heading": "",
        "excel_archived": False,
        "exit_state": "IDLE",
        "protection_exit_latched": False,
        "reconciliation_status": "IDLE",
        "protection_trace": [],
        "phase_audit": [],
        "conversion_gate_audit": [],
    }


def atomic_write(path, data, encoding="utf-8"):
    """Write data via temporary file + fsync + os.replace with Windows retry."""
    directory = os.path.dirname(os.path.abspath(path))
    last_error = None
    with _PERSIST_LOCK:
        for attempt in range(5):
            tmp = os.path.join(
                directory,
                f".{os.path.basename(path)}.{os.getpid()}.{threading.get_ident()}.{attempt}.tmp",
            )
            try:
                with open(tmp, "w", encoding=encoding) as f:
                    f.write(data)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, path)
                return
            except PermissionError as e:
                last_error = e
                try:
                    if os.path.exists(tmp):
                        os.remove(tmp)
                except OSError:
                    pass
                time.sleep(0.08 * (attempt + 1))
        raise last_error
