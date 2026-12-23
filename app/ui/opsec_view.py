"""OPSEC Trace Log panel displaying Noise Score, TRACE % and stealth tips."""
from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE


class OpsecView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("OPSEC // ЖУРНАЛ ШУМА И СЛЕДОВ (TRACE %)")
        title.setObjectName("sectionTitle")
        self.trace_bar = QProgressBar()
        self.trace_bar.setMaximum(100)
        self.trace_bar.setValue(0)
        self.trace_bar.setFixedWidth(220)
        self.trace_bar.setFormat("TRACE: 0%")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.trace_bar)
        root.addLayout(hdr)

        self.hint_lbl = QLabel("Каждая команда из Arsenal оставляет учебный след в журнале IDS/SIEM. Держи TRACE % низким!")
        self.hint_lbl.setObjectName("muted")
        root.addWidget(self.hint_lbl)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setStyleSheet(f"background-color: #05080c; color: {PALETTE['text']}; font-size: 12px;")
        root.addWidget(self.log, 1)

    def refresh(self, events: list[dict]) -> None:
        total_noise = min(100, sum(int(e["noise_score"]) for e in events))
        self.trace_bar.setValue(total_noise)
        self.trace_bar.setFormat(f"TRACE: {total_noise}%")
        lines = []
        for e in events:
            lines.append(
                f"[+{e['noise_score']:02d} noise] ({e['source']}) {e['command']}\n"
                f"   След: {e['trace_note']}\n"
                f"   Тише: {e['quiet_tip']}\n"
            )
        self.log.setPlainText("\n".join(lines) if lines else "Следов пока нет. Запусти команду в Arsenal или Terminal.")
