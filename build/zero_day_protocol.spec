# -*- mode: python ; coding: utf-8 -*-
"""Unified cross-platform PyInstaller spec for ZERO-DAY PROTOCOL (Linux, Windows, macOS)."""
import platform
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
SYS = platform.system()

if SYS == "Windows":
    ICON = str(ROOT / "assets" / "logo" / "zero_day_logo.ico")
elif SYS == "Darwin":
    icns = ROOT / "assets" / "logo" / "zero_day_logo.icns"
    ICON = str(icns if icns.exists() else ROOT / "assets" / "logo" / "zero_day_logo_256.png")
else:
    ICON = str(ROOT / "assets" / "logo" / "zero_day_logo_256.png")

block_cipher = None

a = Analysis(
    [str(ROOT / "main_pygame.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / "assets" / "logo"), "assets/logo"),
        (str(ROOT / "assets" / "room"), "assets/room"),
        (str(ROOT / "assets" / "character"), "assets/character"),
        (str(ROOT / "assets" / "city"), "assets/city"),
        (str(ROOT / "assets" / "music"), "assets/music"),
        (str(ROOT / "locales"), "locales"),
        (str(ROOT / "content"), "content"),
        (str(ROOT / "docker_lab"), "docker_lab"),
    ],
    hiddenimports=["yaml", "pygame", "PIL", "sqlite3"],
    hookspath=[],
    runtime_hooks=[],
    excludes=["PySide6", "tkinter", "test"],
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ZeroDayProtocol",
    debug=False,
    strip=False,
    upx=True,
    console=False,
    icon=ICON,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    name="ZeroDayProtocol",
)

if SYS == "Darwin":
    app = BUNDLE(
        coll,
        name="ZeroDayProtocol.app",
        icon=ICON,
        bundle_identifier="com.atxos.zerodayprotocol",
    )
