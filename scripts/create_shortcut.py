#!/usr/bin/env python3
"""Creates Desktop & Applications shortcuts for ZERO-DAY PROTOCOL on Linux and Windows."""
from __future__ import annotations

import os
import platform
import shutil
import stat
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def create_linux_shortcuts(target_dir: Path) -> list[Path]:
    icon_path = target_dir / "assets" / "logo" / "zero_day_logo_256.png"
    exec_path = target_dir / "main_pygame.py"
    python_bin = shutil.which("python3") or sys.executable

    desktop_entry = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=ZERO-DAY PROTOCOL\n"
        "Comment=Zero-to-Master Cybersecurity Learning Game\n"
        f"Exec={python_bin} {exec_path}\n"
        f"Path={target_dir}\n"
        f"Icon={icon_path}\n"
        "Terminal=false\n"
        "Categories=Game;Education;\n"
        "StartupNotify=true\n"
    )

    created: list[Path] = []
    candidates = [Path.home() / "Desktop", Path.home() / "Рабочий стол"]
    for d in candidates:
        if d.exists() and d.is_dir():
            out = d / "ZeroDayProtocol.desktop"
            out.write_text(desktop_entry, encoding="utf-8")
            os.chmod(out, os.stat(out).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            if shutil.which("gio"):
                subprocess.run(["gio", "set", str(out), "metadata::trusted", "true"], capture_output=True)
            created.append(out)

    apps_dir = Path.home() / ".local" / "share" / "applications"
    apps_dir.mkdir(parents=True, exist_ok=True)
    app_out = apps_dir / "zero-day-protocol.desktop"
    app_out.write_text(desktop_entry, encoding="utf-8")
    os.chmod(app_out, os.stat(app_out).st_mode | stat.S_IXUSR)
    created.append(app_out)
    return created


def create_windows_shortcut(target_dir: Path) -> list[Path]:
    icon_path = target_dir / "assets" / "logo" / "zero_day_logo.ico"
    exe_or_py = target_dir / "main_pygame.py"
    shortcut_path = Path.home() / "Desktop" / "ZERO-DAY PROTOCOL.lnk"
    ps_script = (
        f'$ws = New-Object -ComObject WScript.Shell; '
        f'$s = $ws.CreateShortcut("{shortcut_path}"); '
        f'$s.TargetPath = "{sys.executable}"; '
        f'$s.Arguments = "{exe_or_py}"; '
        f'$s.WorkingDirectory = "{target_dir}"; '
        f'$s.IconLocation = "{icon_path}"; '
        f'$s.Save()'
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=False)
    return [shortcut_path]


def main() -> int:
    target = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT_DIR
    if platform.system() == "Windows":
        paths = create_windows_shortcut(target)
    else:
        paths = create_linux_shortcuts(target)
    for p in paths:
        print(f"✓ Ярлык создан: {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
