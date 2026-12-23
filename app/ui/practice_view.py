"""Endless Practice Mode UI (Тренажёр / Endless Labs)."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE
from app.core.practice_generator import CATEGORIES, PracticeTask


class PracticeView(QWidget):
    generate_requested = Signal(str)           # category
    verify_requested = Signal(object, str)     # PracticeTask, user_input

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._current_task: PracticeTask | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        # Header
        header = QHBoxLayout()
        title = QLabel("ENDLESS LABS // ПРОЦЕДУРНЫЙ ТРЕНАЖЁР")
        title.setObjectName("sectionTitle")
        self.stats_lbl = QLabel("Решено: 0 · Попыток: 0")
        self.stats_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-weight: bold;")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.stats_lbl)
        root.addLayout(header)

        # Controls bar
        ctrl = QFrame()
        ctrl.setObjectName("panel")
        cl = QHBoxLayout(ctrl)
        cl.setContentsMargins(12, 8, 12, 8)
        cl.setSpacing(10)

        cl.addWidget(QLabel("Категория:"))
        self.cat_combo = QComboBox()
        for key, label in CATEGORIES:
            self.cat_combo.addItem(label, key)
        cl.addWidget(self.cat_combo)

        gen_btn = QPushButton("↻ Сгенерировать новую задачу")
        gen_btn.setObjectName("verifyBtn")
        gen_btn.clicked.connect(self._emit_generate)
        cl.addWidget(gen_btn)

        hint_btn = QPushButton("Подсказка")
        hint_btn.setObjectName("hintBtn")
        hint_btn.clicked.connect(self._show_hint)
        cl.addWidget(hint_btn)
        cl.addStretch()

        self.xp_badge = QLabel("+40 XP")
        self.xp_badge.setStyleSheet(f"color: {PALETTE['amber']}; font-weight: bold;")
        cl.addWidget(self.xp_badge)
        root.addWidget(ctrl)

        # Task card
        card = QFrame()
        card.setObjectName("panel")
        tl = QVBoxLayout(card)
        tl.setContentsMargins(14, 12, 14, 12)
        tl.setSpacing(8)

        self.task_title = QLabel("Нажми «Сгенерировать новую задачу» для старта")
        self.task_title.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 15px; font-weight: bold;")
        tl.addWidget(self.task_title)

        self.prompt_lbl = QLabel("")
        self.prompt_lbl.setWordWrap(True)
        self.prompt_lbl.setStyleSheet("font-size: 13px; line-height: 1.4;")
        tl.addWidget(self.prompt_lbl)

        self.artifact = QPlainTextEdit()
        self.artifact.setReadOnly(True)
        self.artifact.setMinimumHeight(150)
        self.artifact.setMaximumHeight(240)
        self.artifact.setStyleSheet(f"background-color: #05080c; color: {PALETTE['green']}; font-size: 12px;")
        tl.addWidget(self.artifact)

        self.path_lbl = QLabel("")
        self.path_lbl.setObjectName("muted")
        tl.addWidget(self.path_lbl)
        root.addWidget(card)

        # Input area (switches between line & code)
        self.line_input = QLineEdit()
        self.line_input.setPlaceholderText("Введи ответ здесь и нажми Enter...")
        self.line_input.returnPressed.connect(self._emit_verify)
        root.addWidget(self.line_input)

        self.code_input = QPlainTextEdit()
        self.code_input.setMinimumHeight(120)
        self.code_input.setVisible(False)
        root.addWidget(self.code_input)

        verify_row = QHBoxLayout()
        self.verify_btn = QPushButton("✓ ПРОВЕРИТЬ ОТВЕТ")
        self.verify_btn.setObjectName("runBtn")
        self.verify_btn.clicked.connect(self._emit_verify)
        verify_row.addWidget(self.verify_btn)
        verify_row.addStretch()
        root.addLayout(verify_row)

        self.feedback = QTextBrowser()
        self.feedback.setMaximumHeight(95)
        root.addWidget(self.feedback)

    def _emit_generate(self) -> None:
        self.generate_requested.emit(str(self.cat_combo.currentData()))

    def _emit_verify(self) -> None:
        if not self._current_task:
            return
        text = self.code_input.toPlainText() if self._current_task.input_mode == "code" else self.line_input.text()
        self.verify_requested.emit(self._current_task, text)

    def _show_hint(self) -> None:
        if not self._current_task:
            return
        self.feedback.setHtml(
            f"<span style='color:{PALETTE['amber']}'><b>Подсказка:</b> {self._current_task.hint}</span>"
        )

    def set_task(self, task: PracticeTask) -> None:
        self._current_task = task
        self.task_title.setText(task.title)
        self.prompt_lbl.setText(task.prompt)
        self.artifact.setPlainText(task.artifact_text)
        self.xp_badge.setText(f"+{task.xp} XP · +{task.xp // 2} CR")
        self.path_lbl.setText(f"Файл на диске: {task.artifact_path}" if task.artifact_path else "")

        is_code = task.input_mode == "code"
        self.line_input.setVisible(not is_code)
        self.code_input.setVisible(is_code)
        if is_code:
            self.code_input.setPlainText(task.starter_code)
        else:
            self.line_input.clear()
        self.feedback.setHtml(
            f"<span style='color:{PALETTE['text_muted']}'>Готово. Реши задачу и нажми <b>✓ ПРОВЕРИТЬ ОТВЕТ</b>.</span>"
        )

    def show_verdict(self, passed: bool, message: str, xp_awarded: int) -> None:
        color = PALETTE["green"] if passed else PALETTE["red"]
        extra = f" (+{xp_awarded} XP, +{xp_awarded // 2} CR)" if passed and xp_awarded > 0 else ""
        self.feedback.setHtml(f"<b style='color:{color}'>{message}{extra}</b>")

    def update_stats(self, solved: int, total: int) -> None:
        self.stats_lbl.setText(f"Решено: {solved} · Попыток: {total}")
