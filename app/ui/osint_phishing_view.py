"""OSINT & Phishing Lab: raw email header analyzer & static OSINT company graph."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE

SAMPLE_EMAIL = """From: "NordBank Security" <security@nordbаnk-auth.lab.local>
Return-Path: <bounce@mailer-promo.lab.local>
Reply-To: support-verify@urgent-reset.lab.local
Received: from relay09.unknown.lab.local (185.14.92.7)
Authentication-Results: spf=fail dkim=none dmarc=fail
Subject: СРОЧНО: подтвердите пароль за 15 минут

Перейдите по ссылке: http://nordbаnk-auth.lab.local/reset
Вложение: invoice_check.zip.scr (маскированное расширение)
"""

OSINT_FINDINGS = [
    ("Домен", "dev-old.apex.lab.local (забытый тестовый поддомен)"),
    ("Уязвимость", "Публичный учебный репозиторий с .env.example"),
    ("Фрагмент лога", "EXIF метаданные PDF раскрыли версию ПО"),
]


class OsintPhishingView(QWidget):
    case_evaluated = Signal(str, str, list, bool)
    send_evidence_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        title = QLabel("OSINT & PHISHING LAB // АНАЛИЗ ПИСЕМ И ПОВЕРХНОСТЬ АТАКИ")
        title.setObjectName("sectionTitle")
        root.addWidget(title)

        tabs = QTabWidget()

        # Phishing Analyzer tab
        ph = QWidget()
        pl = QVBoxLayout(ph)
        pl.setContentsMargins(10, 10, 10, 10)
        mail_view = QPlainTextEdit(SAMPLE_EMAIL)
        mail_view.setReadOnly(True)
        mail_view.setMaximumHeight(180)
        mail_view.setStyleSheet(f"background-color: #05080c; color: {PALETTE['amber']}; font-size: 12px;")
        pl.addWidget(mail_view)

        row = QHBoxLayout()
        row.addWidget(QLabel("Классификация:"))
        self.verdict_combo = QComboBox()
        self.verdict_combo.addItems(["Legit", "Phishing", "Spear-Phishing"])
        row.addWidget(self.verdict_combo)
        row.addStretch()
        pl.addLayout(row)

        self.ioc_checks: dict[str, QCheckBox] = {}
        for key, label in (
            ("spf_dmarc_fail", "SPF=fail / DKIM=none / DMARC=fail"),
            ("lookalike_domain", "Поддельный домен (typosquatting / homograph)"),
            ("reply_to_mismatch", "Несовпадение From и Reply-To"),
            ("suspicious_attachment", "Двойное расширение вложения (.zip.scr)"),
        ):
            cb = QCheckBox(label)
            self.ioc_checks[key] = cb
            pl.addWidget(cb)

        btn = QPushButton("✓ Проверить разбор письма")
        btn.setObjectName("runBtn")
        btn.clicked.connect(self._verify_email)
        pl.addWidget(btn)
        self.ph_feedback = QLabel("")
        self.ph_feedback.setWordWrap(True)
        pl.addWidget(self.ph_feedback)
        pl.addStretch()
        tabs.addTab(ph, "Phishing Analyzer")

        # OSINT Graph tab
        os_page = QWidget()
        ol = QVBoxLayout(os_page)
        ol.setContentsMargins(10, 10, 10, 10)
        ol.addWidget(QLabel("<b>Учебный профиль компании: ApexLab Demo</b> (статические учебные находки)"))
        for kind, val in OSINT_FINDINGS:
            f = QFrame()
            f.setObjectName("panel")
            fl = QHBoxLayout(f)
            fl.setContentsMargins(10, 8, 10, 8)
            fl.addWidget(QLabel(f"<b style='color:{PALETTE['cyan']}'>[{kind}]</b> {val}"), 1)
            eb = QPushButton("📌 В Evidence Board")
            eb.clicked.connect(lambda _=False, v=val: self.send_evidence_requested.emit(v))
            fl.addWidget(eb)
            ol.addWidget(f)
        ol.addStretch()
        tabs.addTab(os_page, "OSINT-граф (ApexLab)")

        root.addWidget(tabs, 1)

    def _verify_email(self) -> None:
        verdict = self.verdict_combo.currentText()
        chosen = [k for k, cb in self.ioc_checks.items() if cb.isChecked()]
        passed = verdict in ("Phishing", "Spear-Phishing") and len(chosen) >= 3
        self.ph_feedback.setText(
            f"✓ Верно! Выявлены признаки фишинга ({len(chosen)}/4 IOC)."
            if passed
            else "Проверь заголовки SPF/DMARC, Reply-To, домен и вложение `.zip.scr`."
        )
        self.ph_feedback.setStyleSheet(f"color: {PALETTE['green'] if passed else PALETTE['amber']}; font-weight: bold;")
        self.case_evaluated.emit("phish_nordbank_01", verdict, chosen, passed)
