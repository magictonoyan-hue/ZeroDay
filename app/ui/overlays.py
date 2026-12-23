"""Cinematic UI overlays & game-feel animation helpers (Title Overlay, Rank Up, Glow, Shake)."""
from __future__ import annotations

from PySide6.QtCore import QEasingCurve, QPoint, QPropertyAnimation, QTimer, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import APP_NAME, APP_SUBTITLE, PALETTE


def apply_glow(widget: QWidget, color_hex: str = "#00f59b", blur: float = 18.0, enabled: bool = True) -> None:
    if not enabled:
        widget.setGraphicsEffect(None)
        return
    eff = QGraphicsDropShadowEffect(widget)
    c = QColor(color_hex)
    c.setAlpha(140)
    eff.setColor(c)
    eff.setBlurRadius(blur)
    eff.setOffset(0, 0)
    widget.setGraphicsEffect(eff)


def animate_progress_bar(bar: QProgressBar, target: int, duration_ms: int = 380) -> None:
    anim = QPropertyAnimation(bar, b"value", bar)
    anim.setDuration(duration_ms)
    anim.setStartValue(bar.value())
    anim.setEndValue(max(bar.minimum(), min(bar.maximum(), target)))
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    anim.start()
    bar._zdp_anim = anim  # keep reference alive until finished


def shake_widget(widget: QWidget, amplitude: int = 6, duration_ms: int = 200) -> None:
    pos = widget.pos()
    anim = QPropertyAnimation(widget, b"pos", widget)
    anim.setDuration(duration_ms)
    anim.setKeyValueAt(0.0, pos)
    anim.setKeyValueAt(0.2, pos + QPoint(-amplitude, 0))
    anim.setKeyValueAt(0.45, pos + QPoint(amplitude, 0))
    anim.setKeyValueAt(0.7, pos + QPoint(-amplitude // 2, 0))
    anim.setKeyValueAt(1.0, pos)
    anim.start()
    widget._zdp_shake = anim


class TitleOverlay(QFrame):
    """Seamless translucent launch overlay hovering directly over the live Terminal Noir room."""

    continue_clicked = Signal()
    new_career_clicked = Signal()
    quick_lab_clicked = Signal()
    language_toggle_clicked = Signal()

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setStyleSheet(
            "QFrame { background-color: rgba(7, 10, 15, 168); border: none; }"
        )
        root = QVBoxLayout(self)
        root.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.setSpacing(14)

        card = QFrame()
        card.setStyleSheet(
            f"QFrame {{ background-color: rgba(13, 18, 26, 228); border: 1px solid {PALETTE['cyan']}; border-radius: 10px; }}"
        )
        card.setFixedWidth(460)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(32, 28, 32, 28)
        cl.setSpacing(12)

        logo = QLabel(f"▸ {APP_NAME}")
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet(f"color: {PALETTE['green']}; font-size: 24px; font-weight: bold; letter-spacing: 2px; border: none; background: transparent;")
        cl.addWidget(logo)

        sub = QLabel(f"{APP_SUBTITLE} // ATX-OS")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 12px; letter-spacing: 1px; border: none; background: transparent;")
        cl.addWidget(sub)

        lang_row = QHBoxLayout()
        lang_row.addStretch()
        self.lang_btn = QPushButton("RU | EN")
        self.lang_btn.setFixedWidth(84)
        self.lang_btn.setToolTip("Switch language / Переключить язык")
        self.lang_btn.clicked.connect(self.language_toggle_clicked.emit)
        lang_row.addWidget(self.lang_btn)
        lang_row.addStretch()
        cl.addLayout(lang_row)

        btn_cont = QPushButton("▸  CONTINUE")
        btn_cont.setObjectName("runBtn")
        btn_cont.setMinimumHeight(40)
        btn_cont.clicked.connect(self.continue_clicked.emit)
        cl.addWidget(btn_cont)

        btn_row = QHBoxLayout()
        btn_new = QPushButton("NEW CAREER")
        btn_new.setMinimumHeight(34)
        btn_new.clicked.connect(self.new_career_clicked.emit)
        btn_lab = QPushButton("QUICK LAB (ENDLESS)")
        btn_lab.setObjectName("verifyBtn")
        btn_lab.setMinimumHeight(34)
        btn_lab.clicked.connect(self.quick_lab_clicked.emit)
        btn_row.addWidget(btn_new)
        btn_row.addWidget(btn_lab)
        cl.addLayout(btn_row)

        root.addWidget(card)
        apply_glow(card, PALETTE["cyan"], blur=26.0, enabled=True)


class RankUpBanner(QFrame):
    """3-second cinematic celebration card for Stage Clear / Rank Up."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setVisible(False)
        self.setFixedWidth(400)
        self.setStyleSheet(
            f"QFrame {{ background-color: rgba(13, 18, 26, 245); border: 1.5px solid {PALETTE['amber']}; border-radius: 10px; }}"
        )
        vl = QVBoxLayout(self)
        vl.setContentsMargins(20, 16, 20, 16)
        vl.setSpacing(4)
        self.kicker = QLabel("★ RANK UP")
        self.kicker.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.kicker.setStyleSheet(f"color: {PALETTE['amber']}; font-size: 11px; font-weight: bold; letter-spacing: 2px; border: none; background: transparent;")
        self.title = QLabel("")
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title.setStyleSheet(f"color: {PALETTE['green']}; font-size: 17px; font-weight: bold; border: none; background: transparent;")
        self.sub = QLabel("")
        self.sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sub.setStyleSheet(f"color: {PALETTE['text']}; font-size: 12px; border: none; background: transparent;")
        vl.addWidget(self.kicker)
        vl.addWidget(self.title)
        vl.addWidget(self.sub)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(lambda: self.setVisible(False))

    def show_banner(self, kicker: str, title: str, subtitle: str, duration_ms: int = 3000) -> None:
        self.kicker.setText(kicker)
        self.title.setText(title)
        self.sub.setText(subtitle)
        self.adjustSize()
        pw = self.parent().width() if self.parent() else 1000
        ph = self.parent().height() if self.parent() else 700
        self.move((pw - self.width()) // 2, (ph - self.height()) // 3)
        self.raise_()
        self.setVisible(True)
        apply_glow(self, PALETTE["amber"], blur=24.0, enabled=True)
        self._timer.start(duration_ms)
