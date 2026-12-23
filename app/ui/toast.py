"""Sleek non-blocking toast notification overlay for XP, achievements & events."""
from __future__ import annotations

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QLabel, QWidget

from app.config import PALETTE


class ToastBanner(QLabel):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setVisible(False)
        self.setWordWrap(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(lambda: self.setVisible(False))

    def show_message(self, text: str, kind: str = "success", duration_ms: int = 3200) -> None:
        accent = {
            "success": PALETTE["green"],
            "info": PALETTE["cyan"],
            "warn": PALETTE["amber"],
            "error": PALETTE["red"],
        }.get(kind, PALETTE["green"])
        self.setStyleSheet(
            f"background-color: rgba(12, 18, 28, 238); color: {accent}; "
            f"border: 1px solid {accent}; border-radius: 6px; padding: 8px 16px; "
            f"font-weight: bold; font-size: 12px;"
        )
        self.setText(text)
        self.adjustSize()
        pw = self.parent().width() if self.parent() else 1000
        self.setFixedWidth(min(460, max(260, self.sizeHint().width() + 20)))
        self.move(pw - self.width() - 22, 74)
        self.raise_()
        self.setVisible(True)
        self._timer.start(duration_ms)
