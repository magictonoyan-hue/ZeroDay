"""Interactive Step-by-Step Mission Guide window (replaces walls of text)."""
from __future__ import annotations

import html
import re

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE
from app.core.models import Mission


def _clean_html(text: str) -> str:
    esc = html.escape(text)
    esc = re.sub(r"\*\*([^*]+)\*\*", r"<b style='color:#e6edf3;'>\1</b>", esc)
    esc = re.sub(
        r"`([^`]+)`",
        f"<code style='background:#131b26;border:1px solid {PALETTE['border_bright']};"
        f"color:{PALETTE['green']};padding:1px 5px;border-radius:3px;'>\\1</code>",
        esc,
    )
    return esc.replace("\n", "<br>")


def _extract_first_cmd(step_text: str) -> str:
    m = re.search(r"`([^`]+)`", step_text)
    return m.group(1).strip() if m else ""


class MissionGuideWidget(QWidget):
    insert_command_requested = Signal(str)
    verify_requested = Signal()
    open_full_theory_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._mission: Mission | None = None
        self._steps: list[str] = []
        self._done: set[int] = set()
        self._idx: int = 0
        self._hint_open: bool = False

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        # Header + Step Progress
        hdr = QHBoxLayout()
        self.title_lbl = QLabel("M01 // Mission Guide")
        self.title_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 14px; font-weight: bold;")
        self.step_badge = QLabel("Шаг 1 / 4")
        self.step_badge.setStyleSheet(f"color: {PALETTE['amber']}; font-size: 12px; font-weight: bold;")
        hdr.addWidget(self.title_lbl, 1)
        hdr.addWidget(self.step_badge)
        root.addLayout(hdr)

        self.progress = QProgressBar()
        self.progress.setFixedHeight(10)
        self.progress.setTextVisible(False)
        root.addWidget(self.progress)

        # Why this matters (1-2 simple sentences)
        why_box = QFrame()
        why_box.setObjectName("card")
        wl = QVBoxLayout(why_box)
        wl.setContentsMargins(10, 8, 10, 8)
        why_hdr = QLabel("ЗАЧЕМ ЭТО НУЖНО")
        why_hdr.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 10px; font-weight: bold;")
        self.why_lbl = QLabel("")
        self.why_lbl.setWordWrap(True)
        self.why_lbl.setTextFormat(Qt.TextFormat.RichText)
        self.why_lbl.setStyleSheet("font-size: 12px; line-height: 1.4;")
        wl.addWidget(why_hdr)
        wl.addWidget(self.why_lbl)
        root.addWidget(why_box)

        # Current Step card
        self.step_card = QFrame()
        self.step_card.setObjectName("panel")
        sl = QVBoxLayout(self.step_card)
        sl.setContentsMargins(12, 12, 12, 12)
        sl.setSpacing(8)

        self.do_hdr = QLabel("ЧТО СДЕЛАТЬ ПРЯМО СЕЙЧАС")
        self.do_hdr.setStyleSheet(f"color: {PALETTE['green']}; font-size: 10px; font-weight: bold;")
        self.step_lbl = QLabel("")
        self.step_lbl.setWordWrap(True)
        self.step_lbl.setTextFormat(Qt.TextFormat.RichText)
        self.step_lbl.setStyleSheet("font-size: 13px; line-height: 1.5;")
        sl.addWidget(self.do_hdr)
        sl.addWidget(self.step_lbl)

        self.cmd_row = QHBoxLayout()
        self.cmd_pill = QLabel("")
        self.cmd_pill.setStyleSheet(
            f"background:#05080c; border:1px solid {PALETTE['border_bright']}; "
            f"color:{PALETTE['green']}; padding:5px 10px; border-radius:4px; "
            f"font-family: 'JetBrains Mono', 'DejaVu Sans Mono', monospace; font-size: 12px;"
        )
        self.paste_btn = QPushButton("Вставить в терминал")
        self.paste_btn.setObjectName("verifyBtn")
        self.paste_btn.clicked.connect(self._emit_paste)
        self.cmd_row.addWidget(self.cmd_pill, 1)
        self.cmd_row.addWidget(self.paste_btn)
        sl.addLayout(self.cmd_row)

        root.addWidget(self.step_card)

        # Collapsible Hint
        self.hint_toggle = QPushButton("▸ Показать подсказку")
        self.hint_toggle.setStyleSheet(f"text-align: left; color: {PALETTE['amber']}; border: 1px dashed {PALETTE['border_bright']};")
        self.hint_toggle.clicked.connect(self._toggle_hint)
        root.addWidget(self.hint_toggle)

        self.hint_lbl = QLabel("")
        self.hint_lbl.setWordWrap(True)
        self.hint_lbl.setTextFormat(Qt.TextFormat.RichText)
        self.hint_lbl.setVisible(False)
        self.hint_lbl.setStyleSheet(
            f"background:#14120a; border:1px solid {PALETTE['amber']}; border-radius:5px; "
            f"padding:8px; color:{PALETTE['text']}; font-size:12px;"
        )
        root.addWidget(self.hint_lbl)

        root.addStretch()

        # Navigation & Verify footer
        nav = QHBoxLayout()
        self.prev_btn = QPushButton("← Назад")
        self.prev_btn.clicked.connect(self._prev_step)
        self.next_btn = QPushButton("Далее →")
        self.next_btn.clicked.connect(self._next_step)
        self.theory_btn = QPushButton("Вся теория")
        self.theory_btn.clicked.connect(self.open_full_theory_requested.emit)
        self.verify_btn = QPushButton("✓ Проверить")
        self.verify_btn.setObjectName("runBtn")
        self.verify_btn.clicked.connect(self.verify_requested.emit)
        nav.addWidget(self.prev_btn)
        nav.addWidget(self.next_btn)
        nav.addStretch()
        nav.addWidget(self.theory_btn)
        nav.addWidget(self.verify_btn)
        root.addLayout(nav)

    def set_mission(self, mission: Mission) -> None:
        self._mission = mission
        self._steps = list(mission.checklist) or [mission.goal_zero or mission.summary]
        self._done.clear()
        self._idx = 0
        self._hint_open = False
        self.hint_lbl.setVisible(False)
        self.hint_toggle.setText("▸ Показать подсказку")
        self.title_lbl.setText(f"M{mission.number:02d} // {mission.title}")

        simple = (mission.blocks.get("simple") if mission.blocks else "") or mission.theory_zero or mission.summary
        # Keep to 1-2 short sentences for zero clutter
        sentences = re.split(r"(?<=[.!?])\s+", simple.strip())
        short_why = " ".join(sentences[:2])
        self.why_lbl.setText(_clean_html(short_why))
        self._render_step()

    def on_terminal_command(self, cmd: str) -> None:
        """Auto-check the current step if the player ran its suggested command."""
        if not self._steps or self._idx >= len(self._steps):
            return
        step_cmd = _extract_first_cmd(self._steps[self._idx])
        c_low = cmd.strip().lower()
        target_head = step_cmd.split()[0].lower() if step_cmd else ""
        if c_low and target_head and c_low.startswith(target_head):
            self._done.add(self._idx)
            self._render_step()
            if self._idx < len(self._steps) - 1:
                self._idx += 1
                self._hint_open = False
                self.hint_lbl.setVisible(False)
                self.hint_toggle.setText("▸ Показать подсказку")
                self._render_step()

    def _render_step(self) -> None:
        if not self._mission or not self._steps:
            return
        total = len(self._steps)
        self.progress.setMaximum(max(1, total))
        self.progress.setValue(len(self._done))
        done_here = self._idx in self._done
        prefix = "✓ " if done_here else ""
        self.step_badge.setText(f"{prefix}Шаг {self._idx + 1} / {total}")
        border = PALETTE["green"] if done_here else PALETTE["border_bright"]
        self.step_card.setStyleSheet(
            f"QFrame#panel {{ background-color: {PALETTE['panel']}; border: 1px solid {border}; border-radius: 6px; }}"
        )
        self.do_hdr.setText("✓ ШАГ ВЫПОЛНЕН" if done_here else "ЧТО СДЕЛАТЬ ПРЯМО СЕЙЧАС")
        step_text = self._steps[self._idx]
        self.step_lbl.setText(_clean_html(step_text))

        cmd = _extract_first_cmd(step_text)
        self.cmd_pill.setVisible(bool(cmd))
        self.paste_btn.setVisible(bool(cmd))
        self.cmd_pill.setText(cmd)

        hint_text = (
            self._mission.hints[min(self._idx, len(self._mission.hints) - 1)]
            if self._mission.hints
            else "Выполни команду выше в окне терминала слева."
        )
        self.hint_lbl.setText(_clean_html(hint_text))
        self.prev_btn.setEnabled(self._idx > 0)
        self.next_btn.setEnabled(self._idx < total - 1)

    def _emit_paste(self) -> None:
        cmd = self.cmd_pill.text().strip()
        if cmd:
            self.insert_command_requested.emit(cmd)

    def _toggle_hint(self) -> None:
        self._hint_open = not self._hint_open
        self.hint_lbl.setVisible(self._hint_open)
        self.hint_toggle.setText("▾ Скрыть подсказку" if self._hint_open else "▸ Показать подсказку")

    def _prev_step(self) -> None:
        if self._idx > 0:
            self._idx -= 1
            self._render_step()

    def _next_step(self) -> None:
        if self._idx < len(self._steps) - 1:
            self._idx += 1
            self._render_step()
