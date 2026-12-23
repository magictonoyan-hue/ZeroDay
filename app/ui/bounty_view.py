"""Bounty Board (Contracts), Career Ladder & Upgrade Shop."""
from __future__ import annotations

import random

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE

CAREER_LEVELS = [
    (0, "Intern"),
    (100, "Junior Dev / SOC L1"),
    (300, "AppSec Engineer"),
    (650, "Red Team Operator"),
    (1200, "Lead Security Architect"),
]

SHOP_ITEMS = [
    ("book_cheatsheet", "Справочник ATX Field Guide", 80, "Открывает дополнительные схемы в заметках и +15 XP бонус."),
    ("desk_lamp_pro", "Профессиональная лампа", 120, "Улучшает атмосферу комнаты (+Настроение)."),
    ("home_server_nvme", "Апгрейд домашнего сервера", 250, "Ускоряет учебный полигон и даёт статус Pro-лаборатории."),
]

SAMPLE_CONTRACTS = [
    ("b_nordbank", "NordBank Lab", "Аудит подозрительного auth.log", "Зафиксированы неудачные входы — найди атакующий IP.", "linux_logs", "zero", 60, 25),
    ("b_finapp", "FinApp Demo", "Патч SQL-инъекции в поиске", "Перепиши уязвимый запрос на параметризованный.", "sql_sqli", "bachelor", 95, 40),
    ("b_cloudnet", "CloudNet Corp", "Расчёт подсети для DMZ", "Определи адрес сети и число хостов для сегмента.", "networks_cidr", "bachelor", 85, 35),
    ("b_vault", "VaultCore", "Разбор многослойного токена", "Декодируй цепочку кодировок для расследования.", "crypto_encoding", "master", 120, 50),
]


def get_career_title(rep: int) -> str:
    cur = CAREER_LEVELS[0][1]
    for thresh, title in CAREER_LEVELS:
        if rep >= thresh:
            cur = title
    return cur


class BountyView(QWidget):
    contract_started = Signal(str, str)  # contract_id, category
    upgrade_bought = Signal(str, int)    # item_id, cost_cr
    generate_bounty_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("BOUNTY BOARD // КОНТРАКТЫ, КАРЬЕРА И МАГАЗИН")
        title.setObjectName("sectionTitle")
        self.career_lbl = QLabel("Карьера: Intern · Репутация: 0 · CR: 0")
        self.career_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-weight: bold;")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.career_lbl)
        root.addLayout(hdr)

        tabs = QTabWidget()

        # Contracts tab
        c_page = QWidget()
        cl = QVBoxLayout(c_page)
        cl.setContentsMargins(10, 10, 10, 10)
        gen_btn = QPushButton("+ Сгенерировать новый контракт")
        gen_btn.setObjectName("verifyBtn")
        gen_btn.clicked.connect(self.generate_bounty_requested.emit)
        cl.addWidget(gen_btn, alignment=Qt.AlignmentFlag.AlignLeft)
        self.contracts_box = QVBoxLayout()
        self.contracts_box.setSpacing(8)
        cl.addLayout(self.contracts_box)
        cl.addStretch()
        tabs.addTab(c_page, "Биржа контрактов")

        # Shop tab
        s_page = QWidget()
        sl = QVBoxLayout(s_page)
        sl.setContentsMargins(10, 10, 10, 10)
        self.shop_box = QVBoxLayout()
        self.shop_box.setSpacing(8)
        sl.addLayout(self.shop_box)
        sl.addStretch()
        tabs.addTab(s_page, "Магазин улучшений (CR)")

        root.addWidget(tabs, 1)

    def refresh(self, bounties: list[dict], credits: int, rep: int, owned_items: set[str]) -> None:
        self.career_lbl.setText(f"Карьера: {get_career_title(rep)} · Репутация: {rep} · CR: {credits}")

        for box in (self.contracts_box, self.shop_box):
            while box.count():
                it = box.takeAt(0)
                if it.widget():
                    it.widget().deleteLater()

        for b in bounties:
            f = QFrame()
            f.setObjectName("panel")
            fl = QHBoxLayout(f)
            fl.setContentsMargins(12, 10, 12, 10)
            done = b["status"] == "completed"
            st_col = PALETTE["green"] if done else PALETTE["amber"]
            lbl = QLabel(
                f"<b style='color:{PALETTE['cyan']}'>{b['title']}</b> · {b['client']}<br>"
                f"<span style='color:{PALETTE['text_muted']}'>{b['story']}</span><br>"
                f"<span style='color:{st_col};font-size:11px;'>Награда: +{b['reward_cr']} CR · +{b['reward_rep']} Rep</span>"
            )
            lbl.setWordWrap(True)
            fl.addWidget(lbl, 1)
            btn = QPushButton("✓ Выполнен" if done else "Принять в тренажёре")
            btn.setEnabled(not done)
            if not done:
                btn.setObjectName("runBtn")
                btn.clicked.connect(lambda _=False, cid=b["contract_id"], cat=b["category"]: self.contract_started.emit(cid, cat))
            fl.addWidget(btn)
            self.contracts_box.addWidget(f)

        for item_id, name, cost, desc in SHOP_ITEMS:
            owned = item_id in owned_items
            f = QFrame()
            f.setObjectName("panel")
            fl = QHBoxLayout(f)
            fl.setContentsMargins(12, 10, 12, 10)
            lbl = QLabel(f"<b>{name}</b> · <span style='color:{PALETTE['amber']}'>{cost} CR</span><br><span style='color:{PALETTE['text_muted']}'>{desc}</span>")
            lbl.setWordWrap(True)
            fl.addWidget(lbl, 1)
            btn = QPushButton("✓ Куплено" if owned else f"Купить ({cost} CR)")
            btn.setEnabled(not owned and credits >= cost)
            if not owned:
                btn.clicked.connect(lambda _=False, iid=item_id, c=cost: self.upgrade_bought.emit(iid, c))
            fl.addWidget(btn)
            self.shop_box.addWidget(f)


from PySide6.QtCore import Qt  # noqa: E402
