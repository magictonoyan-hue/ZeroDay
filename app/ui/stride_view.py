"""Interactive Threat Modeling (STRIDE) view."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE

STRIDE_CATS = [
    "Spoofing",
    "Tampering",
    "Repudiation",
    "Information Disclosure",
    "Denial of Service",
    "Elevation of Privilege",
]

MITIGATIONS = [
    "mTLS + проверка сертификатов",
    "Параметризованные запросы (?)",
    "Подпись и аудит-логи",
    "Rate Limiting + очереди",
    "RBAC / принцип минимальных привилегий",
    "Шифрование + private ACL",
]

ARCH_NODES = [
    ("client", "Client (Browser / CLI)", ["Spoofing", "Tampering"], "mTLS + проверка сертификатов"),
    ("api_gw", "API Gateway", ["Denial of Service", "Spoofing"], "Rate Limiting + очереди"),
    ("auth_svc", "Auth Service", ["Spoofing", "Elevation of Privilege", "Repudiation"], "Подпись и аудит-логи"),
    ("db", "Database (SQLite / PG)", ["Tampering", "Information Disclosure"], "Параметризованные запросы (?)"),
    ("storage", "External Storage (S3)", ["Information Disclosure", "Elevation of Privilege"], "Шифрование + private ACL"),
    ("mq", "Message Queue", ["Tampering", "Denial of Service"], "RBAC / принцип минимальных привилегий"),
]


class StrideView(QWidget):
    node_scored = Signal(str, list, str, int)  # node_id, chosen_threats, mitigation, score

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._active = ARCH_NODES[0]

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("THREAT MODELING // STRIDE (ИНТЕРАКТИВНАЯ АРХИТЕКТУРА)")
        title.setObjectName("sectionTitle")
        self.cov_lbl = QLabel("Покрытие узла: —")
        self.cov_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-weight: bold;")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.cov_lbl)
        root.addLayout(hdr)

        body = QHBoxLayout()
        self.node_list = QListWidget()
        self.node_list.setFixedWidth(250)
        for nid, label, _, _ in ARCH_NODES:
            it = QListWidgetItem(label)
            it.setData(256, nid)
            self.node_list.addItem(it)
        self.node_list.currentRowChanged.connect(self._on_node_changed)
        body.addWidget(self.node_list)

        panel = QFrame()
        panel.setObjectName("panel")
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(14, 12, 14, 12)
        pl.setSpacing(8)

        self.node_lbl = QLabel("Узел: Client")
        self.node_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 15px; font-weight: bold;")
        pl.addWidget(self.node_lbl)
        pl.addWidget(QLabel("1. Отметь применимые категории угроз STRIDE:"))

        self.checks: dict[str, QCheckBox] = {}
        for cat in STRIDE_CATS:
            cb = QCheckBox(cat)
            self.checks[cat] = cb
            pl.addWidget(cb)

        pl.addWidget(QLabel("2. Выбери основную контрмеру:"))
        self.mit_combo = QComboBox()
        self.mit_combo.addItems(MITIGATIONS)
        pl.addWidget(self.mit_combo)

        btn = QPushButton("✓ Оценить покрытие угроз")
        btn.setObjectName("runBtn")
        btn.clicked.connect(self._evaluate)
        pl.addWidget(btn)

        self.feedback = QLabel("")
        self.feedback.setWordWrap(True)
        pl.addWidget(self.feedback)
        pl.addStretch()

        body.addWidget(panel, 1)
        root.addLayout(body, 1)
        self.node_list.setCurrentRow(0)

    def _on_node_changed(self, row: int) -> None:
        if 0 <= row < len(ARCH_NODES):
            self._active = ARCH_NODES[row]
            self.node_lbl.setText(f"Узел архитектуры: {self._active[1]}")
            for cb in self.checks.values():
                cb.setChecked(False)
            self.feedback.clear()

    def _evaluate(self) -> None:
        nid, label, expected_threats, expected_mit = self._active
        chosen = [k for k, cb in self.checks.items() if cb.isChecked()]
        mit = self.mit_combo.currentText()
        exp_set = set(expected_threats)
        hit = len(exp_set & set(chosen))
        wrong = len(set(chosen) - exp_set)
        t_score = max(0, int(round(((hit / max(1, len(exp_set))) * 70) - wrong * 10)))
        m_score = 30 if mit == expected_mit else 0
        total = max(0, min(100, t_score + m_score))

        self.cov_lbl.setText(f"Покрытие узла: {total}%")
        col = PALETTE["green"] if total >= 80 else PALETTE["amber"]
        self.feedback.setText(f"Оценка `{label}`: {total}/100. Рекомендуемая контрмера: {expected_mit}.")
        self.feedback.setStyleSheet(f"color: {col}; font-weight: bold;")
        self.node_scored.emit(nid, chosen, mit, total)
