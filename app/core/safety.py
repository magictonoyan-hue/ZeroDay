"""Mid-game safety helpers: crash logging to user data dir and compact bug report export."""
from __future__ import annotations

import platform
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

from app.core.paths import user_data_dir

APP_VERSION = "v9.0"


def crash_log_path() -> Path:
    """Return path to crash.log inside the OS-standard user data directory."""
    d = user_data_dir()
    d.mkdir(parents=True, exist_ok=True)
    return d / "crash.log"


def log_crash(context: str, exc: BaseException) -> Path:
    """Append a timestamped traceback to crash.log without raising."""
    path = crash_log_path()
    try:
        ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
        tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        entry = f"\n=== [{ts}] {APP_VERSION} | {context} ===\n{tb}"
        with path.open("a", encoding="utf-8", errors="replace") as f:
            f.write(entry)
    except Exception:
        pass
    return path


def tail_crash_log(max_lines: int = 30) -> str:
    """Return the last N lines of crash.log (or a clean status line if empty)."""
    path = crash_log_path()
    if not path.exists():
        return "(no crashes recorded)"
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        if not lines:
            return "(crash.log is empty)"
        return "\n".join(lines[-max_lines:])
    except Exception as exc:
        return f"(unable to read crash.log: {exc})"


def export_bug_report(active_mission_id: str = "", db_path: Path | None = None, out_path: Path | None = None) -> Path:
    """Write a short diagnostic bug report to ~/ZeroDay_BugReport.txt."""
    target = out_path or (Path.home() / "ZeroDay_BugReport.txt")
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    bak_info = "n/a"
    if db_path is not None:
        bak = db_path.with_suffix(".db.bak")
        bak_info = f"{bak} ({'exists' if bak.exists() else 'missing'})"
    report = (
        f"ZERO-DAY PROTOCOL Bug Report\n"
        f"============================\n"
        f"Timestamp:      {ts}\n"
        f"Version:        {APP_VERSION}\n"
        f"OS:             {platform.system()} {platform.release()} ({platform.machine()})\n"
        f"Python:         {sys.version.split()[0]}\n"
        f"Active mission: {active_mission_id or '(none)'}\n"
        f"Crash log:      {crash_log_path()}\n"
        f"DB backup:      {bak_info}\n"
        f"\n--- Last 30 lines of crash.log ---\n"
        f"{tail_crash_log(30)}\n"
    )
    target.write_text(report, encoding="utf-8")
    return target
