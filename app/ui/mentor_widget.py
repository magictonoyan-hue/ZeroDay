"""VEX AI Mentor chat widget backed by instant offline Local RAG (SQLite FTS5)."""
from __future__ import annotations

import html

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE
from app.core.rag_engine import RagHit


class MentorWidget(QWidget):
    source_clicked = Signal(str, str)  # source_type, source_id

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._on_ask = None
        self._on_hint = None
        self._on_explain_error = None
        self._on_remind_theory = None
        self._on_tools_cheatsheet = None

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("MENTOR // VEX (OFFLINE LOCAL RAG · SQLite FTS5)")
        title.setObjectName("sectionTitle")
        self.hint_lbl = QLabel("Подсказки: —")
        self.hint_lbl.setStyleSheet(f"color: {PALETTE['amber']}; font-weight: bold;")
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.hint_lbl)
        root.addLayout(header)

        actions = QHBoxLayout()
        self.hint_btn = QPushButton("💡 Подсказка")
        self.hint_btn.setObjectName("hintBtn")
        self.hint_btn.clicked.connect(lambda: self._on_hint() if self._on_hint else None)
        self.explain_btn = QPushButton("🩺 Объяснить последнюю ошибку")
        self.explain_btn.clicked.connect(lambda: self._on_explain_error() if self._on_explain_error else None)
        self.theory_btn = QPushButton("📘 Теория текущего урока")
        self.theory_btn.clicked.connect(lambda: self._on_remind_theory() if self._on_remind_theory else None)
        self.tools_btn = QPushButton("🧰 Шпаргалка по инструментам")
        self.tools_btn.clicked.connect(lambda: self._on_tools_cheatsheet() if self._on_tools_cheatsheet else None)

        actions.addWidget(self.hint_btn)
        actions.addWidget(self.explain_btn)
        actions.addWidget(self.theory_btn)
        actions.addWidget(self.tools_btn)
        actions.addStretch()
        root.addLayout(actions)

        self.chat = QTextBrowser()
        root.addWidget(self.chat, 1)

        # Dynamic clickable source buttons populated from RAG results
        self.sources_row = QHBoxLayout()
        self.sources_row.setSpacing(6)
        root.addLayout(self.sources_row)

        input_row = QHBoxLayout()
        self.filter_combo = QComboBox()
        self.filter_combo.setMinimumWidth(145)
        for label, key in (
            ("Фильтр: Всё", "all"),
            ("Текущий урок", "current_lesson"),
            ("Глоссарий", "glossary"),
            ("Инструменты", "tool"),
            ("Ошибки", "error"),
            ("My Toolkit", "toolkit"),
        ):
            self.filter_combo.addItem(label, key)
        input_row.addWidget(self.filter_combo)

        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("Поиск по базе знаний или вопрос (например: «права», «nmap», «KeyError», «подсеть»)...")
        self.input_edit.returnPressed.connect(self._send)
        send_btn = QPushButton("НАЙТИ / СПРОСИТЬ")
        send_btn.setObjectName("verifyBtn")
        send_btn.clicked.connect(self._send)
        input_row.addWidget(self.input_edit, 1)
        input_row.addWidget(send_btn)
        root.addLayout(input_row)

    def bind_callbacks(self, on_ask, on_hint, on_explain_error, on_remind_theory=None, on_tools_cheatsheet=None) -> None:
        self._on_ask = on_ask
        self._on_hint = on_hint
        self._on_explain_error = on_explain_error
        self._on_remind_theory = on_remind_theory
        self._on_tools_cheatsheet = on_tools_cheatsheet

    def get_filter(self) -> str:
        return str(self.filter_combo.currentData() or "all")

    def set_hint_status(self, remaining: int, total: int, mode_label: str) -> None:
        if total == 0:
            self.hint_lbl.setText(f"Подсказки отключены ({mode_label})")
        else:
            self.hint_lbl.setText(f"Осталось подсказок: {remaining} / {total} ({mode_label})")

    def set_sources(self, hits: list[RagHit]) -> None:
        while self.sources_row.count():
            it = self.sources_row.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        if not hits:
            return
        lbl = QLabel("Источники:")
        lbl.setObjectName("muted")
        self.sources_row.addWidget(lbl)
        for h in hits[:3]:
            btn_text = {
                "lesson": f"Открыть урок: {h.title[:18]}",
                "glossary": f"Glossary: {h.source_id[:16]}",
                "tool": f"Arsenal: {h.source_id}",
                "toolkit": f"Toolkit: {h.source_id[:16]}",
                "error": f"Ошибка: {h.source_id[:16]}",
            }.get(h.source_type, h.title[:18])
            b = QPushButton(btn_text)
            b.setStyleSheet("padding: 3px 8px; font-size: 11px;")
            b.clicked.connect(lambda _=False, st=h.source_type, sid=h.source_id: self.source_clicked.emit(st, sid))
            self.sources_row.addWidget(b)
        self.sources_row.addStretch()

    def set_messages(self, messages: list[dict[str, str]]) -> None:
        blocks = []
        for msg in messages:
            sender = msg.get("sender", "VEX")
            text = html.escape(msg.get("content", "")).replace("\n", "<br>")
            if sender == "USER":
                color = PALETTE["cyan"]
                bg = "#0c1926"
                label = "ОПЕРАТОР"
            else:
                color = PALETTE["amber"]
                bg = "#141923"
                label = "VEX [LOCAL RAG]"
            blocks.append(
                f"<div style='background:{bg};border-left:3px solid {color};"
                f"padding:8px 10px;margin:6px 0;border-radius:3px;'>"
                f"<b style='color:{color};font-size:11px;'>{label}</b><br>"
                f"<span style='color:{PALETTE['text']}'>{text}</span></div>"
            )
        if not blocks:
            blocks.append(
                f"<div style='color:{PALETTE['text_muted']};padding:12px;'>"
                f"VEX работает полностью офлайн на базе SQLite FTS5 (BM25) + словаря синонимов. "
                f"Задай вопрос или нажми быструю кнопку выше."
                f"</div>"
            )
        self.chat.setHtml("".join(blocks))
        self.chat.verticalScrollBar().setValue(self.chat.verticalScrollBar().maximum())

    def _send(self) -> None:
        text = self.input_edit.text().strip()
        if not text:
            return
        self.input_edit.clear()
        if self._on_ask:
            self._on_ask(text)
