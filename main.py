#!/usr/bin/env python3
"""Entry point for ZERO-DAY PROTOCOL: Zero-to-Master Edition (ATX-OS)."""
from __future__ import annotations

import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from app.config import APP_NAME, ROOT_DIR
from app.core.database import Database
from app.theme import build_stylesheet
from app.ui.character_dialog import CharacterCreationDialog
from app.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    icon_p = ROOT_DIR / "assets" / "logo" / "zero_day_logo_128.png"
    if icon_p.exists():
        app.setWindowIcon(QIcon(str(icon_p)))
    temp_db = Database()
    saved_theme = temp_db.get_meta("ui_theme", "atx_dark") or "atx_dark"
    app.setStyleSheet(build_stylesheet(saved_theme))
    char = temp_db.get_character()
    xp = int(temp_db.get_profile().get("xp", 0))
    if not char.get("created"):
        dlg = CharacterCreationDialog(char, xp=xp, is_first_launch=True)
        if dlg.exec() == dlg.DialogCode.Accepted and dlg.result_data:
            d = dlg.result_data
            temp_db.save_character(
                name=d["name"],
                handle=d["handle"],
                outfit=d["outfit"],
                hair=d["hair"],
                accessory=d["accessory"],
                accent_color=d["accent_color"],
                room_theme=d["room_theme"],
                quick_start=d["quick_start"],
                sound_enabled=d["sound_enabled"],
                mark_created=True,
            )
    temp_db.close()

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
