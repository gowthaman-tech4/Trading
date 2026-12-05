"""Optional asynchronous push notifications via ntfy.sh."""

import json
import os
import threading
import requests

from .config import PUSH_CONFIG_FILE
from .utils import stamp

PUSH_TOPIC = ""
PUSH_ENABLED = False


def load_push_config():
    """Load push notification settings from local JSON file."""
    global PUSH_TOPIC, PUSH_ENABLED
    try:
        with open(PUSH_CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        PUSH_TOPIC = str(cfg.get("topic", "")).strip()
        PUSH_ENABLED = bool(cfg.get("enabled", False))
    except Exception:
        PUSH_TOPIC, PUSH_ENABLED = "", False
    return PUSH_TOPIC, PUSH_ENABLED


def valid_push_topic(topic):
    """Validate ntfy topic length and allowed characters."""
    topic = str(topic or "").strip()
    return 8 <= len(topic) <= 128 and all(ch.isalnum() or ch in "-_" for ch in topic)


def save_push_config(topic, enabled):
    """Atomically persist push notification settings."""
    global PUSH_TOPIC, PUSH_ENABLED
    PUSH_TOPIC, PUSH_ENABLED = str(topic or "").strip(), bool(enabled)
    try:
        tmp = PUSH_CONFIG_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"topic": PUSH_TOPIC, "enabled": PUSH_ENABLED}, f, indent=2)
        os.replace(tmp, PUSH_CONFIG_FILE)
        return None
    except Exception as e:
        return str(e)


def push_send(topic, title, message, priority=3, tags=None):
    """Send ntfy push in a daemon thread; failure never affects trading."""
    topic = str(topic or "").strip()
    if not topic:
        return

    def worker():
        try:
            url = "https://ntfy.sh/" + topic
            headers = {
                "Title": title[:100],
                "Priority": str(priority),
                "Tags": ",".join(tags or ["chart_with_upwards_trend"]),
                "Content-Type": "text/plain; charset=utf-8",
            }
            response = requests.post(url, data=message.encode("utf-8"), headers=headers, timeout=(2.5, 4.0))
            response.raise_for_status()
        except Exception as exc:
            print(f"PUSH NOTIFICATION FAILED (non-blocking): {exc}", flush=True)

    threading.Thread(target=worker, daemon=True, name="DelexPushNotify").start()


def notify_event(logmsg, mode):
    """Whitelist important strategy log events; ignore routine monitor chatter."""
    if not PUSH_ENABLED or not PUSH_TOPIC:
        return
    m = str(logmsg)
    title, priority, tags = None, 3, ["chart_with_upwards_trend"]
    if "BOT STARTED" in m:
        title, priority, tags = "DelexCryptBot · Bot Started", 4, ["rocket"]
    elif m.startswith(("S C-", "S P-", "B C-", "B P-")):
        if "exit:" in m or "reduce_only" in m:
            title, tags = "DelexCryptBot · Exit Fill", ["checkered_flag"]
        else:
            title, tags = "DelexCryptBot · Order", ["money_with_wings"]
    elif "Premium Ratio" in m and "adjusting" in m:
        title, tags = "DelexCryptBot · Adjustment", ["arrows_counterclockwise"]
    elif "Straddle formed" in m or "Iron fly formed" in m:
        title, tags = "DelexCryptBot · Strategy Conversion", ["white_check_mark"]
    elif "OVERALL PROFIT TARGET EXIT" in m or "PROFIT TARGET EXIT" in m:
        title, priority, tags = "DelexCryptBot · Profit Target Exit", 5, ["tada", "white_check_mark"]
    elif "MAX-LOSS EXIT" in m or "PROTECTION EXIT" in m or "RISK EXIT" in m:
        title, priority, tags = "DelexCryptBot · Risk Exit", 5, ["warning"]
    elif "CLOSE ALL INITIATED" in m:
        title, priority, tags = "DelexCryptBot · Closing Positions", 4, ["warning"]
    elif "POSITION FLAT CONFIRMED" in m or "CLOSED ALL (" in m:
        title, priority, tags = "DelexCryptBot · Positions Closed", 5, ["white_check_mark"]
    elif "ORDER FAILED" in m or "LIVE CLOSE UNCONFIRMED" in m or "PARTIAL/UNCONFIRMED" in m:
        title, priority, tags = "DelexCryptBot · Order Error", 5, ["rotating_light"]
    elif "MARKET DATA CRITICAL" in m:
        title, priority, tags = "DelexCryptBot · Data Warning", 4, ["warning"]
    elif "BOT STOPPED" in m or "PUBLIC WEBSOCKET" in m:
        title, tags = "DelexCryptBot · Bot Status", ["information_source"]
    if title:
        text = f"Mode: {mode}\nTime: {stamp()} IST\n{m}"
        push_send(PUSH_TOPIC, title, text, priority, tags)


load_push_config()
