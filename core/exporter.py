"""
exporter.py
===========
Handles CSV export of logs, schedules, and payroll records.
After saving the file, it opens it in the system default application
(e.g. Excel or Notepad on Windows).
"""

import csv
import os
import subprocess
import sys
import logging
from pathlib import Path
from datetime import datetime

from core import database as db

logger = logging.getLogger(__name__)


def _default_export_dir() -> Path:
    """Use the user's Desktop as the default export location."""
    desktop = Path.home() / "Desktop"
    if not desktop.exists():
        desktop = Path.home()
    return desktop


def _open_file(path: str):
    """Open a file with the OS default application."""
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)
        elif sys.platform == "darwin":
            subprocess.call(["open", path])
        else:
            subprocess.call(["xdg-open", path])
    except Exception as exc:
        logger.warning("Could not open file automatically: %s", exc)


def _timestamp_suffix() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def export_logs(dest_dir: str | None = None) -> str:
    """
    Export the audit log table to a CSV file.
    Returns the path of the created file.
    """
    rows = db.get_all_logs(limit=10000)
    dest = Path(dest_dir) if dest_dir else _default_export_dir()
    filepath = dest / f"ssmat_logs_{_timestamp_suffix()}.csv"

    fieldnames = ["id", "timestamp", "event_type", "username",
                  "details", "ip_address"]

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "id":         row.get("id"),
                "timestamp":  row.get("timestamp"),
                "event_type": row.get("event_type"),
                "username":   row.get("username") or "(system)",
                "details":    row.get("details"),
                "ip_address": row.get("ip_address"),
            })

    logger.info("Exported logs to %s", filepath)
    _open_file(str(filepath))
    return str(filepath)


def export_schedules(dest_dir: str | None = None) -> str:
    """Export all schedule records to CSV."""
    rows = db.get_all_schedules()
    dest = Path(dest_dir) if dest_dir else _default_export_dir()
    filepath = dest / f"ssmat_schedules_{_timestamp_suffix()}.csv"

    fieldnames = ["id", "staff_name", "date", "shift_start",
                  "shift_end", "notes", "updated_at"]

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

    logger.info("Exported schedules to %s", filepath)
    _open_file(str(filepath))
    return str(filepath)


def export_payroll(dest_dir: str | None = None) -> str:
    """Export all payroll records to CSV."""
    rows = db.get_all_payroll()
    dest = Path(dest_dir) if dest_dir else _default_export_dir()
    filepath = dest / f"ssmat_payroll_{_timestamp_suffix()}.csv"

    fieldnames = ["id", "staff_name", "period", "salary",
                  "allowances", "deductions", "net_pay", "notes", "updated_at"]

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})

    logger.info("Exported payroll to %s", filepath)
    _open_file(str(filepath))
    return str(filepath)
