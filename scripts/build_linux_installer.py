#!/usr/bin/env python3
"""Builds clean self-extracting Linux installer: dist/ZeroDayProtocol-Setup.run (excludes personal data/*.db)."""
from __future__ import annotations

import base64
import io
import os
import stat
import tarfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "dist"
OUT_FILE = DIST_DIR / "ZeroDayProtocol-Setup.run"

EXCLUDE_DIRS = {"data", "dist", "__pycache__", ".git", ".pytest_cache", "venv", ".venv"}
EXCLUDE_EXTS = {".db", ".pyc", ".pyo", ".log"}


def should_include(path: Path) -> bool:
    for part in path.relative_to(ROOT_DIR).parts:
        if part in EXCLUDE_DIRS:
            return False
    if path.suffix.lower() in EXCLUDE_EXTS:
        return False
    return True


def build_installer() -> Path:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    included = 0
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for item in sorted(ROOT_DIR.rglob("*")):
            if item.is_file() and should_include(item):
                rel = item.relative_to(ROOT_DIR)
                tf.add(item, arcname=str(rel))
                included += 1

    payload_b64 = base64.encodebytes(buf.getvalue()).decode("ascii")

    script = f'''#!/usr/bin/env bash
set -e
APP_NAME="ZERO-DAY PROTOCOL"
INSTALL_DIR="$HOME/.local/share/zero_day_protocol"

if command -v zenity >/dev/null 2>&1 && [ -n "$DISPLAY$WAYLAND_DISPLAY" ]; then
    zenity --question --title="$APP_NAME — Установка" --text="Установить $APP_NAME в $INSTALL_DIR и создать ярлык на рабочем столе?" || exit 0
else
    echo "=== $APP_NAME — Установщик ==="
    read -r -p "Установить в $INSTALL_DIR и создать ярлык? [Y/n]: " ans
    case "$ans" in
        [nN]*) echo "Отменено."; exit 0 ;;
    esac
fi

mkdir -p "$INSTALL_DIR"
ARCHIVE_LINE=$(awk '/^__ARCHIVE_BELOW__$/{{print NR + 1; exit 0;}}' "$0")
tail -n +"$ARCHIVE_LINE" "$0" | base64 -d | tar -xz -C "$INSTALL_DIR"

python3 "$INSTALL_DIR/scripts/create_shortcut.py" "$INSTALL_DIR" || true

if command -v zenity >/dev/null 2>&1 && [ -n "$DISPLAY$WAYLAND_DISPLAY" ]; then
    if zenity --question --title="$APP_NAME" --text="Установка завершена! Запустить игру сейчас?"; then
        nohup python3 "$INSTALL_DIR/main_pygame.py" >/dev/null 2>&1 &
    fi
else
    echo "✓ Установка завершена! Ярлык создан на рабочем столе."
    echo "  Запуск: python3 $INSTALL_DIR/main_pygame.py"
fi
exit 0
__ARCHIVE_BELOW__
{payload_b64}'''

    OUT_FILE.write_text(script, encoding="utf-8")
    os.chmod(OUT_FILE, os.stat(OUT_FILE).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    size_kb = OUT_FILE.stat().st_size / 1024
    print(f"✓ Собрано: {OUT_FILE} ({included} файлов, {size_kb:.1f} KB)")
    return OUT_FILE


if __name__ == "__main__":
    build_installer()
