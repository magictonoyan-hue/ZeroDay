"""Cross-platform path helpers supporting regular Python and PyInstaller (sys._MEIPASS)."""
from __future__ import annotations

import os
import platform
import sys
from pathlib import Path


def resource_root() -> Path:
    """Return root directory for read-only bundled assets (assets/, locales/, content/)."""
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        return Path(meipass)
    return Path(__file__).resolve().parent.parent.parent


def resource_path(*parts: str) -> Path:
    return resource_root().joinpath(*parts)


def user_data_dir() -> Path:
    """Return OS-standard writable directory for SQLite saves and lab workspaces."""
    sys_name = platform.system()
    if sys_name == "Windows":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else (Path.home() / "AppData" / "Roaming")
        return base / "ZeroDayProtocol"
    if sys_name == "Darwin":
        return Path.home() / "Library" / "Application Support" / "ZeroDayProtocol"
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else (Path.home() / ".local" / "share")
    return base / "zero_day_protocol"
