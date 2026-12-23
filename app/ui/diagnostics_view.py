"""Smart Diagnostics & Spaced Repetition view (Weak Spots / Flash Drills)."""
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

SKILL_TIPS = {
    "SyntaxError": "Проверь закрытие скобок, кавычек и двоеточие `:` после if/for/def.",
    "IndentationError": "В Python отступы строго 4 пробела без смешивания табов.",
    "NameError": "Проверь регистр букв и то, что переменная объявлена до использования.",
    "TypeError": "Не складывай строку и число напрямую — используй `f\"...\"` или `int()`.",
    "KeyError": "Используй безопасное обращение `d.get(key, default)`.",
    "linux_logs": "Фильтруй логи через `grep -E 'Failed|401' | sort | uniq -c | sort -nr`.",
    "python_coding": "Разбивай задачу на шаги: вход -> цикл/фильтр -> проверка пустого списка.",
    "sql_sqli": "Никогда не подставляй пользовательский ввод через f-строки — используй `?`.",
    "networks_cidr": "Помни: usable хостов в IPv4 = `2^(32 - prefix) - 2`.",
    "crypto_encoding": "Декодируй многослойные цепочки строго в обратном порядке.",
    "security_tools": "Повторяй ключевые флаги: `nmap -sV -sC`, `sqlmap --dbs`, `tshark -Y`.",
}


class DiagnosticsView(QWidget):
    flash_drill_requested = Signal(str)  # skill/category

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(12)

        hdr = QHBoxLayout()
        title = QLabel("WEAK SPOTS // ДИАГНОСТИКА ОШИБОК И ИНТЕРВАЛЬНОЕ ПОВТОРЕНИЕ")
        title.setObjectName("sectionTitle")
        hdr.addWidget(title)
        hdr.addStretch()
        drill_btn = QPushButton("⚡ Быстрая тренировка (2 мин)")
        drill_btn.setObjectName("runBtn")
        drill_btn.clicked.connect(lambda: self.flash_drill_requested.emit(self._top_skill))
        hdr.addWidget(drill_btn)
        root.addLayout(hdr)

        self._top_skill = "linux_logs"

        self.cards_box = QVBoxLayout()
        self.cards_box.setSpacing(8)
        root.addLayout(self.cards_box)

        q_title = QLabel("ОЧЕРЕДЬ ИНТЕРВАЛЬНОГО ПОВТОРЕНИЯ (1 / 3 / 7 СЕССИЙ)")
        q_title.setStyleSheet(f"color: {PALETTE['cyan']}; font-weight: bold; margin-top: 8px;")
        root.addWidget(q_title)

        self.queue_box = QVBoxLayout()
        self.queue_box.setSpacing(5)
        root.addLayout(self.queue_box)
        root.addStretch()

    def refresh(self, weak_spots: list[dict], review_queue: list[dict]) -> None:
        for box in (self.cards_box, self.queue_box):
            while box.count():
                item = box.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()

        if not weak_spots:
            lbl = QLabel("Пока нет зафиксированных слабых мест. Ошибаться — нормально, система автоматически подсветит темы для повторения!")
            lbl.setWordWrap(True)
            lbl.setObjectName("muted")
            self.cards_box.addWidget(lbl)
            self._top_skill = "linux_logs"
        else:
            self._top_skill = weak_spots[0]["skill"]
            for i, ws in enumerate(weak_spots, 1):
                sk = ws["skill"]
                tip = SKILL_TIPS.get(sk, "Перечитай теорию и выполни короткий дрилл в Endless Labs.")
                f = QFrame()
                f.setObjectName("panel")
                fl = QHBoxLayout(f)
                fl.setContentsMargins(12, 10, 12, 10)
                txt = QLabel(
                    f"<b style='color:{PALETTE['red']}'>#{i} {sk}</b> "
                    f"<span style='color:{PALETTE['text_muted']}'>(ошибок: {ws['error_count']})</span><br>"
                    f"<span>{tip}</span>"
                )
                txt.setWordWrap(True)
                fl.addWidget(txt, 1)
                b = QPushButton("Повторить")
                b.setObjectName("hintBtn")
                b.clicked.connect(lambda _=False, s=sk: self.flash_drill_requested.emit(s))
                fl.addWidget(b)
                self.cards_box.addWidget(f)

        if not review_queue:
            ql = QLabel("Очередь повторения пуста.")
            ql.setObjectName("muted")
            self.queue_box.addWidget(ql)
        else:
            for r in review_queue[:8]:
                st = "✓ Освоено" if r["mastered"] else f"Интервал: {r['interval_sessions']} сесс."
                ql = QLabel(f"• {r['skill']} — {st}")
                ql.setStyleSheet(f"color: {PALETTE['green'] if r['mastered'] else PALETTE['text']}; font-size: 12px;")
                self.queue_box.addWidget(ql)
