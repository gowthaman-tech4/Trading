"""Multi-sheet Excel workbook archival and download helper."""

import io
import os
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from ..config import (
    BOT_RELEASE,
    COLUMNS,
    FAST_PROTECTION_SECONDS,
    FLY_TRAIL_FRACTION,
    LIVE_MAX_LOTS,
    LIVE_TRADING_ENABLED,
    LOT_BTC,
    POLL_SECONDS,
    PROTECTION_MAX_BUFFER_USD,
    PROTECTION_MIN_BUFFER_USD,
    PROTECTION_RISK_STOP_FRACTION,
    PROTECTION_SPREAD_MULTIPLIER,
    RATIO_LIMIT,
    REQUEST_TIMEOUT,
    REST_FAILURE_BACKOFF,
    STRANGLE_MAX_LOSS_FRACTION,
    STRANGLE_PROFIT_LOCK_FRACTION,
    STRANGLE_TAKE_PROFIT_FRACTION,
    WS_QUOTE_MAX_AGE_SECONDS,
)
from ..utils import now_ist, pnl_s, stamp


def append_trade_to_excel(eng):
    """Append completed trade to persistent workbook; ledger mirrors Position Ledger."""
    if eng.s.get("excel_archived"):
        return
    path = eng.trade_xlsx
    if os.path.exists(path):
        wb = load_workbook(path)
    else:
        wb = Workbook()
        ws0 = wb.active
        ws0.title = "Position Ledger"
        ws0.append(COLUMNS)
        logs = wb.create_sheet("Execution Activity")
        logs.append(["Trade Heading", "Activity Entry"])

    ws = wb["Position Ledger"]
    if ws.max_row == 1 and ws.cell(1, 1).value is None:
        ws.append(COLUMNS)

    heading = eng.s.get("trade_heading") or (
        f"TRADE SET · {stamp()} · {eng.mode} · Expiry {eng.s.get('expiry')} · {eng.s.get('lots')} lots"
    )
    ws.append([heading] + [None] * (len(COLUMNS) - 1))

    rows = eng.table().to_dict("records")
    for row in rows:
        if row.get("Date") == "Total":
            continue
        ws.append([row.get(col, "") for col in COLUMNS])

    final_row = {c: "" for c in COLUMNS}
    final_row["Date"] = "FINAL PROFIT"
    final_row["Realised P&L"] = pnl_s(float(eng.s.get("final") or 0.0))
    ws.append([final_row.get(col, "") for col in COLUMNS])

    logs_ws = wb["Execution Activity"] if "Execution Activity" in wb.sheetnames else wb.create_sheet("Execution Activity")
    for group in eng.sets:
        if group.get("heading") == heading:
            for line in reversed(group.get("lines", [])):
                logs_ws.append([heading, line])
            break

    for row in ws.iter_rows():
        if row[0].value and str(row[0].value).startswith("TRADE SET"):
            for cell in row:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="17365D")
    for row in ws.iter_rows():
        if row[0].value == "FINAL PROFIT":
            for cell in row:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="287A47")

    for sheet in wb.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for col_cells in sheet.columns:
            max_len = min(45, max(10, max((len(str(c.value or "")) for c in col_cells), default=10) + 2))
            sheet.column_dimensions[col_cells[0].column_letter].width = max_len

    diag_ws = wb["Run Diagnostics"] if "Run Diagnostics" in wb.sheetnames else wb.create_sheet("Run Diagnostics")
    if diag_ws.max_row == 1 and diag_ws.cell(1, 1).value is None:
        diag_ws.delete_rows(1, 1)
        diag_ws.append([
            "Run ID", "Bot Release", "Mode", "Expiry", "Lots", "Start Time (IST)",
            "Close Time (IST)", "Exit Reason", "Final Realized P&L", "Fallback Quote Used",
            "Market Data Warning Logged", "Exit Data Health", "Exit Data Age (s)",
            "Exit Data Failure Count",
        ])
    activity_lines = [line for group in eng.sets if group.get("heading") == heading for line in group.get("lines", [])]
    fallback_used = any("fallback mark used" in line.lower() for line in activity_lines)
    market_warning = any(
        ("MARKET DATA" in line.upper() or "CLOSE WARNING" in line.upper() or "PAPER EXIT PRICE WARNING" in line.upper())
        for line in activity_lines
    )
    exit_health, exit_age, exit_failures = eng.data_health_snapshot()
    diag_ws.append([
        eng.s.get("trade_run_id") or heading, BOT_RELEASE, eng.mode,
        eng.s.get("expiry", ""), eng.s.get("lots", ""), eng.s.get("trade_started_at", ""),
        now_ist().strftime("%Y-%m-%d %H:%M:%S IST"), eng.s.get("exit_reason", ""),
        pnl_s(float(eng.s.get("final") or 0.0)), "YES" if fallback_used else "NO",
        "YES" if market_warning else "NO", exit_health,
        round(exit_age, 2) if exit_age < 999999 else "N/A", exit_failures,
    ])
    diag_ws.freeze_panes = "A2"
    diag_ws.auto_filter.ref = diag_ws.dimensions

    trace_ws = wb["Protection Trace"] if "Protection Trace" in wb.sheetnames else wb.create_sheet("Protection Trace")
    if trace_ws.max_row == 1 and trace_ws.cell(1, 1).value is None:
        trace_ws.delete_rows(1, 1)
        trace_ws.append(["Run ID", "Timestamp (IST)", "Source", "Decision", "Liquidation P&L", "Protected Floor", "Trigger", "Quote Health", "Detail"])
    for tr in eng.s.get("protection_trace", []):
        trace_ws.append([
            eng.s.get("trade_run_id") or heading, tr.get("time_ist"), tr.get("source"),
            tr.get("decision"), tr.get("liquidation_pnl"), tr.get("protected_floor"),
            tr.get("trigger"), tr.get("quote_health"), tr.get("detail"),
        ])
    trace_ws.freeze_panes = "A2"
    trace_ws.auto_filter.ref = trace_ws.dimensions

    phase_ws = wb["Phase P&L Audit"] if "Phase P&L Audit" in wb.sheetnames else wb.create_sheet("Phase P&L Audit")
    if phase_ws.max_row == 1 and phase_ws.cell(1, 1).value is None:
        phase_ws.delete_rows(1, 1)
        phase_ws.append([
            "Run ID", "Timestamp (IST)", "Transition", "Strangle Realized P&L",
            "80% Protected Floor", "Conversion Liquidation P&L", "Floor Breached At Conversion",
            "Iron Fly Profit Arm", "Iron Fly Max Profit", "Iron Fly Max Loss",
        ])
    for audit in eng.s.get("phase_audit", []):
        phase_ws.append([
            eng.s.get("trade_run_id") or heading, audit.get("time_ist"), audit.get("phase"),
            audit.get("strangle_realized_pnl"), audit.get("locked_floor"),
            audit.get("conversion_liquidation_pnl"),
            "YES" if audit.get("floor_breached_at_conversion") else "NO",
            audit.get("profit_arm_level"), audit.get("fly_max_profit"), audit.get("fly_max_loss"),
        ])
    phase_ws.freeze_panes = "A2"
    phase_ws.auto_filter.ref = phase_ws.dimensions

    gate_ws = wb["Conversion Gate Audit"] if "Conversion Gate Audit" in wb.sheetnames else wb.create_sheet("Conversion Gate Audit")
    if gate_ws.max_row == 1 and gate_ws.cell(1, 1).value is None:
        gate_ws.delete_rows(1, 1)
        gate_ws.append([
            "Run ID", "Timestamp (IST)", "Decision", "Strangle Realized P&L", "Protected Floor",
            "Current Liquidation P&L", "Estimated Wing Spread Cost", "Projected Conversion P&L",
            "Call Wing", "Put Wing", "Floor Preserved", "Detail",
        ])
    for audit in eng.s.get("conversion_gate_audit", []):
        gate_ws.append([
            eng.s.get("trade_run_id") or heading, audit.get("time_ist"), audit.get("decision"),
            audit.get("strangle_realized_pnl"), audit.get("protected_floor"),
            audit.get("current_liquidation_pnl"), audit.get("estimated_wing_spread_cost"),
            audit.get("projected_conversion_pnl"), audit.get("call_wing"), audit.get("put_wing"),
            "YES" if audit.get("floor_preserved") else "NO", audit.get("detail"),
        ])
    gate_ws.freeze_panes = "A2"
    gate_ws.auto_filter.ref = gate_ws.dimensions

    fee_ws = wb["Exchange Fee Audit"] if "Exchange Fee Audit" in wb.sheetnames else wb.create_sheet("Exchange Fee Audit")
    if fee_ws.max_row == 1 and fee_ws.cell(1, 1).value is None:
        fee_ws.delete_rows(1, 1)
        fee_ws.append([
            "Run ID", "Contract", "Entry Order ID", "Entry Fill Price", "Entry Commission",
            "Exit Order ID", "Exit Fill Price", "Exit Commission", "Gross Leg P&L",
            "Net Leg P&L After Known Fees", "Fee Coverage",
        ])
    for leg in eng.s.get("legs", []):
        entry_fee, exit_fee = leg.get("entry_commission"), leg.get("exit_commission")
        gross_leg = eng.leg_pnl(leg)
        fee_complete = entry_fee is not None and exit_fee is not None
        net_leg = gross_leg - float(entry_fee or 0) - float(exit_fee or 0) if fee_complete else None
        fee_ws.append([
            eng.s.get("trade_run_id") or heading, leg.get("sym"), leg.get("entry_order_id"),
            leg.get("entry"), entry_fee, leg.get("exit_order_id"), leg.get("exit"), exit_fee,
            round(gross_leg, 8), round(net_leg, 8) if net_leg is not None else None,
            "COMPLETE" if fee_complete else "INCOMPLETE / LEGACY OR API FIELD MISSING",
        ])
    fee_ws.freeze_panes = "A2"
    fee_ws.auto_filter.ref = fee_ws.dimensions

    for cell in diag_ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="17365D")

    config_ws = wb["Configuration Snapshot"] if "Configuration Snapshot" in wb.sheetnames else wb.create_sheet("Configuration Snapshot")
    if config_ws.max_row == 1 and config_ws.cell(1, 1).value is None:
        config_ws.delete_rows(1, 1)
        config_ws.append(["Configuration / Runtime Parameter", "Value", "Purpose / Context"])
    elif config_ws.max_row == 0:
        config_ws.append(["Configuration / Runtime Parameter", "Value", "Purpose / Context"])
    config_ws.append([f"CONFIGURATION SNAPSHOT · {eng.s.get('trade_run_id') or heading}", None, None])

    snapshot = [
        ("Bot Release", BOT_RELEASE, "Exact source release"),
        ("Run ID", eng.s.get("trade_run_id") or heading, "Unique trade set traceability"),
        ("Trade Start", eng.s.get("trade_started_at", ""), "Trade start timestamp IST"),
        ("Trade Close", now_ist().strftime("%Y-%m-%d %H:%M:%S IST"), "Archive timestamp IST"),
        ("Exit Reason", eng.s.get("exit_reason", ""), "Completion reason"),
        ("Final Realized P&L", pnl_s(float(eng.s.get("final") or 0.0)), "Final closed-trade P&L"),
        ("Mode", eng.mode, "Paper simulation / Live production"),
        ("Expiry", eng.s.get("expiry", ""), "Trade configuration"),
        ("Lots", eng.s.get("lots", ""), "Trade configuration"),
        ("LOT_BTC", LOT_BTC, "Contract size constant"),
        ("RATIO_LIMIT", RATIO_LIMIT, "Premium ratio adjustment"),
        ("STRANGLE_TAKE_PROFIT_FRACTION", STRANGLE_TAKE_PROFIT_FRACTION, "Initial-reference target"),
        ("STRANGLE_MAX_LOSS_FRACTION", STRANGLE_MAX_LOSS_FRACTION, "Strangle risk-stop reference"),
        ("STRANGLE_PROFIT_LOCK_FRACTION", STRANGLE_PROFIT_LOCK_FRACTION, "Booked profit lock"),
        ("FLY_TRAIL_FRACTION", FLY_TRAIL_FRACTION, "Iron Fly trail"),
        ("PROTECTION_MIN_BUFFER_USD", PROTECTION_MIN_BUFFER_USD, "Protection allowance"),
        ("PROTECTION_SPREAD_MULTIPLIER", PROTECTION_SPREAD_MULTIPLIER, "Protection allowance"),
        ("PROTECTION_MAX_BUFFER_USD", PROTECTION_MAX_BUFFER_USD, "Protection allowance cap"),
        ("PROTECTION_RISK_STOP_FRACTION", PROTECTION_RISK_STOP_FRACTION, "Pre-arm risk stop"),
        ("LIVE_MAX_LOTS", LIVE_MAX_LOTS, "Software cap, not safe-size guidance"),
        ("LIVE_TRADING_ENABLED", LIVE_TRADING_ENABLED, "Hard lock for Live opening/automated orders"),
        ("REQUEST_TIMEOUT", str(REQUEST_TIMEOUT), "Connect/read timeout"),
        ("POLL_SECONDS", POLL_SECONDS, "REST monitoring cadence"),
        ("FAST_PROTECTION_SECONDS", FAST_PROTECTION_SECONDS, "Cached WS check cadence"),
        ("WS_QUOTE_MAX_AGE_SECONDS", WS_QUOTE_MAX_AGE_SECONDS, "Quote freshness threshold"),
        ("REST_FAILURE_BACKOFF", str(REST_FAILURE_BACKOFF), "Retry backoff"),
    ]
    for item in snapshot:
        config_ws.append(list(item))
    config_ws.freeze_panes = "A2"
    config_ws.auto_filter.ref = config_ws.dimensions
    for cell in config_ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="17365D")
    for row in config_ws.iter_rows():
        if row[0].value and str(row[0].value).startswith("CONFIGURATION SNAPSHOT"):
            for cell in row:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="365F91")
    for sheet in (diag_ws, config_ws):
        for col_cells in sheet.columns:
            max_len = min(55, max(12, max((len(str(c.value or "")) for c in col_cells), default=12) + 2))
            sheet.column_dimensions[col_cells[0].column_letter].width = max_len

    wb.save(path)
    eng.s["excel_archived"] = True
    eng.log(f"EXCEL ARCHIVE UPDATED · {path} · final profit {pnl_s(float(eng.s.get('final') or 0.0))}")


def build_excel_bytes(eng):
    """Return persistent trade workbook bytes; create an initial workbook if absent."""
    if os.path.exists(eng.trade_xlsx):
        with open(eng.trade_xlsx, "rb") as f:
            return f.read()
    wb = Workbook()
    ws = wb.active
    ws.title = "Position Ledger"
    ws.append(COLUMNS)
    logs = wb.create_sheet("Execution Activity")
    logs.append(["Trade Heading", "Activity Entry"])
    for group in eng.sets:
        for line in reversed(group.get("lines", [])):
            logs.append([group.get("heading", ""), line])
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
