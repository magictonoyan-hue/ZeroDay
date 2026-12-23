"""Multi-stage Kill Chain & Blue Team Replay view (strictly local fictional lab nodes)."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE

KILL_CHAIN_STAGES = [
    ("Initial Access", "Perimeter Web (`web.lab.local`)", "Найдена учебная точка входа на периметре (устаревший эндпоинт + SQLi).", "Закрыть параметризацией запросов и убрать `/backup-old`."),
    ("Privilege Escalation", "App Server (`app.lab.local`)", "Обнаружены небезопасные права на локальный скрипт/SUID.", "Выставить `chmod 700` и убрать лишние `sudo`-права."),
    ("Credential & Lateral Move", "Internal DB (`db.lab.local`)", "Учебный токен в конфиге позволил перейти во внутренний сегмент.", "Вынести секреты в env/Vault, включить сегментацию сети."),
    ("Directory / Auth Lite", "Auth Controller (`dc.lab.local`)", "Проверка доступа к учётным записям на уровне домена.", "Включить MFA, ротацию ключей и аудит-логи в SIEM."),
]


class KillChainView(QWidget):
    stage_advanced = Signal(str, int, str, bool)  # scenario_id, stage_idx, mode, completed

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._mode = "red"
        self._idx = 0
        self._blue_unlocked = False

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("KILL CHAIN // МНОГОЭТАПНЫЙ СЦЕНАРИЙ И BLUE TEAM REPLAY")
        title.setObjectName("sectionTitle")
        self.mode_lbl = QLabel("Режим: RED WALKTHROUGH")
        self.mode_lbl.setStyleSheet(f"color: {PALETTE['red']}; font-weight: bold;")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.mode_lbl)
        root.addLayout(hdr)

        self.cards_box = QVBoxLayout()
        self.cards_box.setSpacing(8)
        root.addLayout(self.cards_box)

        btn_row = QHBoxLayout()
        self.step_btn = QPushButton("▸ Разобрать текущий этап")
        self.step_btn.setObjectName("runBtn")
        self.step_btn.clicked.connect(self._advance)
        self.blue_btn = QPushButton("🛡 Запустить Blue Team Replay")
        self.blue_btn.setObjectName("verifyBtn")
        self.blue_btn.setEnabled(False)
        self.blue_btn.clicked.connect(self._start_blue)
        btn_row.addWidget(self.step_btn)
        btn_row.addWidget(self.blue_btn)
        btn_row.addStretch()
        root.addLayout(btn_row)
        root.addStretch()

        self._render()

    def _render(self) -> None:
        while self.cards_box.count():
            it = self.cards_box.takeAt(0)
            if it.widget():
                it.widget().deleteLater()

        for i, (st, node, red_desc, blue_fix) in enumerate(KILL_CHAIN_STAGES):
            done = i < self._idx
            active = i == self._idx
            border = PALETTE["green"] if done else (PALETTE["cyan"] if (active and self._mode == "blue") else (PALETTE["red"] if active else PALETTE["border"]))
            f = QFrame()
            f.setStyleSheet(f"QFrame {{ background: {PALETTE['panel']}; border: 1px solid {border}; border-radius: 6px; }}")
            fl = QVBoxLayout(f)
            fl.setContentsMargins(12, 8, 12, 8)
            desc = blue_fix if self._mode == "blue" else red_desc
            st_mark = "✓" if done else ("▸" if active else "○")
            fl.addWidget(QLabel(f"<b style='color:{border}'>{st_mark} Этап {i+1}: {st}</b> — {node}<br><span style='color:{PALETTE['text_muted']}'>{desc}</span>"))
            self.cards_box.addWidget(f)

    def _advance(self) -> None:
        if self._idx < len(KILL_CHAIN_STAGES):
            self._idx += 1
        completed = self._idx >= len(KILL_CHAIN_STAGES)
        if completed and self._mode == "red":
            self._blue_unlocked = True
            self.blue_btn.setEnabled(True)
        self.stage_advanced.emit("corp_chain_01", self._idx, self._mode, completed)
        self._render()

    def _start_blue(self) -> None:
        self._mode = "blue"
        self._idx = 0
        self.mode_lbl.setText("Режим: BLUE TEAM REPLAY (закрытие звеньев)")
        self.mode_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-weight: bold;")
        self.step_btn.setText("✓ Закрыть звено защиты")
        self._render()
