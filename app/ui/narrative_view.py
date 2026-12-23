"""Narrative Mail, NPC Trust Bars, Story Choices & Dynamic ATX-News Feed."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE

DEFAULT_NPCS = [
    ("vex", "VEX", "ИИ-наставник ATX-OS", 75, "Дружелюбное", "Продолжай практику — каждый разбор ошибки усиливает тебя."),
    ("elena", "Елена Ковалёва", "Куратор InfoSec · NordBank Lab", 55, "Нейтральное", "Нам нужны аккуратные специалисты, умеющие документировать патчи."),
    ("spectre", "Spectre_0x", "Контакт с форума", 40, "Нейтральное", "В сети снова шум вокруг старых SQL-эндпоинтов. Будь внимателен."),
    ("artem", "Артём Ли", "Техлид · FinApp", 60, "Дружелюбное", "Спасибо за проверку стенда! Если поможешь с CSP — буду обязан."),
    ("dmitry", "Дмитрий Орлов", "Старший аналитик SOC", 50, "Нейтральное", "Жду свежий Incident Report на доске улик после следующего инцидента."),
]

STORY_DILEMMAS = [
    (
        "dilemma_sqli_disclosure",
        "Дело FinApp: найдена учебная SQL-инъекция",
        "Во время аудита ты нашёл критичную SQLi на стенде стартапа FinApp. Как поступишь?",
        [
            ("Тихо закрыть и передать отчёт (+репутация у FinApp)", "artem", 20, "Помощь стартапу: FinApp закрывает дыру"),
            ("Запросить повышенную оплату за срочный патч (+CR)", "spectre", 15, "Сделка закрыта: эксперт запросил премию"),
            ("Опубликовать честный разбор без утечки данных (+доверие SOC)", "dmitry", 20, "Открытый разбор SQLi получил высокую оценку SOC"),
        ],
    ),
]


class NarrativeView(QWidget):
    choice_made = Signal(str, str, str, str, int, str)  # choice_id, title, decision, npc_id, trust_delta, news_headline

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        title = QLabel("MAIL & ATX-NEWS // КОНТАКТЫ (NPC), РЕШЕНИЯ И НОВОСТИ МИРА")
        title.setObjectName("sectionTitle")
        root.addWidget(title)

        tabs = QTabWidget()

        # Tab 1: NPCs & Choices
        npc_page = QWidget()
        nl = QVBoxLayout(npc_page)
        nl.setContentsMargins(8, 8, 8, 8)
        nl.setSpacing(10)
        self.npc_box = QVBoxLayout()
        self.npc_box.setSpacing(6)
        nl.addLayout(self.npc_box)

        d_hdr = QLabel("СЮЖЕТНЫЕ РАЗВИЛКИ И РЕШЕНИЯ")
        d_hdr.setStyleSheet(f"color: {PALETTE['amber']}; font-weight: bold; margin-top: 8px;")
        nl.addWidget(d_hdr)
        self.dilemma_box = QVBoxLayout()
        self.dilemma_box.setSpacing(8)
        nl.addLayout(self.dilemma_box)
        nl.addStretch()
        tabs.addTab(npc_page, "Контакты NPC и решения")

        # Tab 2: ATX-News Feed
        news_page = QWidget()
        nw_l = QVBoxLayout(news_page)
        nw_l.setContentsMargins(8, 8, 8, 8)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        cont = QWidget()
        self.news_box = QVBoxLayout(cont)
        self.news_box.setSpacing(8)
        scroll.setWidget(cont)
        nw_l.addWidget(scroll)
        tabs.addTab(news_page, "Лента ATX-News")

        root.addWidget(tabs, 1)

    def refresh(self, npcs: list[dict], choices: dict[str, dict], news: list[dict]) -> None:
        for box in (self.npc_box, self.dilemma_box, self.news_box):
            while box.count():
                it = box.takeAt(0)
                if it.widget():
                    it.widget().deleteLater()

        for npc in npcs:
            f = QFrame()
            f.setObjectName("panel")
            fl = QHBoxLayout(f)
            fl.setContentsMargins(12, 8, 12, 8)
            info = QLabel(
                f"<b style='color:{PALETTE['cyan']}'>{npc['name']}</b> "
                f"<span style='color:{PALETTE['text_muted']};font-size:11px;'>— {npc['role']} ({npc['mood']})</span><br>"
                f"<span style='font-size:12px;'>«{npc['last_message']}»</span>"
            )
            info.setWordWrap(True)
            fl.addWidget(info, 1)
            pb = QProgressBar()
            pb.setFixedWidth(130)
            pb.setFixedHeight(14)
            pb.setMaximum(100)
            pb.setValue(int(npc["trust"]))
            pb.setFormat(f"Доверие: {npc['trust']}%")
            fl.addWidget(pb)
            self.npc_box.addWidget(f)

        for cid, ctitle, cdesc, options in STORY_DILEMMAS:
            f = QFrame()
            f.setObjectName("panel")
            fl = QVBoxLayout(f)
            fl.setContentsMargins(12, 10, 12, 10)
            fl.setSpacing(6)
            fl.addWidget(QLabel(f"<b style='color:{PALETTE['amber']}'>{ctitle}</b><br>{cdesc}"))
            if cid in choices:
                done = QLabel(f"✓ Решение принято: {choices[cid]['decision']}")
                done.setStyleSheet(f"color: {PALETTE['green']}; font-weight: bold;")
                fl.addWidget(done)
            else:
                row = QHBoxLayout()
                for label, npc_id, delta, headline in options:
                    b = QPushButton(label)
                    b.clicked.connect(
                        lambda _=False, _cid=cid, _t=ctitle, _l=label, _n=npc_id, _d=delta, _h=headline: self.choice_made.emit(_cid, _t, _l, _n, _d, _h)
                    )
                    row.addWidget(b)
                fl.addLayout(row)
            self.dilemma_box.addWidget(f)

        for item in news:
            f = QFrame()
            f.setObjectName("panel")
            fl = QVBoxLayout(f)
            fl.setContentsMargins(12, 8, 12, 8)
            fl.addWidget(
                QLabel(
                    f"<span style='color:{PALETTE['amber']};font-size:10px;font-weight:bold;'>[{item['tag']}]</span> "
                    f"<b style='color:{PALETTE['text']}'>{item['headline']}</b><br>"
                    f"<span style='color:{PALETTE['text_muted']};font-size:12px;'>{item['body']}</span>"
                )
            )
            self.news_box.addWidget(f)
        self.news_box.addStretch()
