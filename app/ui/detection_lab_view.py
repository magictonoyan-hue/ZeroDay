"""Detection Engineering Lab: Sigma YAML rules editor & TP/FN/FP evaluator."""
from __future__ import annotations

import yaml
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtCore import Qt

from app.config import PALETTE

SAMPLE_LOGS = [
    {"is_attack": True, "text": "2026-12-15 ERROR authd: Failed password for root from 185.14.92.7"},
    {"is_attack": True, "text": "2026-12-15 WARN nginx: GET /item?id=1 UNION SELECT password FROM users"},
    {"is_attack": True, "text": "2026-12-15 CRITICAL auditd: execve=/usr/bin/chmod u+s /tmp/helper"},
    {"is_attack": False, "text": "2026-12-15 INFO authd: Accepted publickey for alice from 10.10.0.5"},
    {"is_attack": False, "text": "2026-12-15 INFO nginx: GET /docs/getting-started HTTP/1.1 200"},
    {"is_attack": False, "text": "2026-12-15 INFO auditd: execve=/usr/bin/python3 healthcheck.py"},
]

DEFAULT_SIGMA = """title: Detect Suspicious Auth, SQLi and SUID Activity
logsource:
  category: security_logs
detection:
  selection:
    - Failed password for root
    - UNION SELECT
    - chmod u+s
  filter:
    - healthcheck.py
  condition: selection and not filter
"""


class DetectionLabView(QWidget):
    rule_evaluated = Signal(str, str, str, int, int, int, bool)  # rule_id, title, yaml, tp, fn, fp, passed

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("DETECTION LAB // SIGMA RULES & SIEM (TP / FN / FP)")
        title.setObjectName("sectionTitle")
        self.metrics_lbl = QLabel("TP: — · FN: — · FP: —")
        self.metrics_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-weight: bold;")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.metrics_lbl)
        root.addLayout(hdr)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.editor = QPlainTextEdit(DEFAULT_SIGMA)
        splitter.addWidget(self.editor)

        self.output = QTextBrowser()
        self.output.setHtml(f"<span style='color:{PALETTE['text_muted']}'>Нажми <b>RUN DETECTION</b>, чтобы прогнать Sigma-правило по тестовым логам (3 атаки + 3 обычных события).</span>")
        splitter.addWidget(self.output)
        splitter.setSizes([520, 480])
        root.addWidget(splitter, 1)

        btn_row = QHBoxLayout()
        run_btn = QPushButton("▶ RUN DETECTION")
        run_btn.setObjectName("runBtn")
        run_btn.clicked.connect(self.run_detection)
        reset_btn = QPushButton("Сбросить шаблон")
        reset_btn.clicked.connect(lambda: self.editor.setPlainText(DEFAULT_SIGMA))
        btn_row.addWidget(run_btn)
        btn_row.addWidget(reset_btn)
        btn_row.addStretch()
        root.addLayout(btn_row)

    def run_detection(self) -> None:
        raw = self.editor.toPlainText()
        try:
            doc = yaml.safe_load(raw) or {}
            title = str(doc.get("title", "Custom Sigma Rule"))
            det = doc.get("detection", {}) or {}
            sel = [str(x).lower() for x in det.get("selection", []) if str(x).strip()]
            flt = [str(x).lower() for x in det.get("filter", []) if str(x).strip()]
            if not sel:
                self.output.setHtml(f"<b style='color:{PALETTE['red']}'>Ошибка: список `detection.selection` пуст.</b>")
                return
        except Exception as exc:
            self.output.setHtml(f"<b style='color:{PALETTE['red']}'>Ошибка YAML: {exc}</b>")
            return

        tp = fn = fp = 0
        lines = []
        for entry in SAMPLE_LOGS:
            low = entry["text"].lower()
            matched = any(k in low for k in sel) and not any(f in low for f in flt)
            if entry["is_attack"] and matched:
                tp += 1
                lines.append(f"<div style='color:{PALETTE['green']}'>[TP] ПОЙМАНО: {entry['text']}</div>")
            elif entry["is_attack"] and not matched:
                fn += 1
                lines.append(f"<div style='color:{PALETTE['red']}'>[FN] ПРОПУЩЕНО: {entry['text']}</div>")
            elif not entry["is_attack"] and matched:
                fp += 1
                lines.append(f"<div style='color:{PALETTE['amber']}'>[FP] ЛОЖНАЯ ТРЕВОГА: {entry['text']}</div>")
            else:
                lines.append(f"<div style='color:{PALETTE['text_muted']}'>[TN] Норма: {entry['text']}</div>")

        passed = fn == 0 and fp == 0
        self.metrics_lbl.setText(f"TP: {tp} · FN: {fn} · FP: {fp}")
        col = PALETTE["green"] if passed else PALETTE["amber"]
        verdict = "✓ ПРАВИЛО ПРОЙДЕНО (100% детекта, 0 ложных срабатываний)!" if passed else "Доработай `selection` / `filter`, чтобы достичь FN=0 и FP=0."
        self.output.setHtml(f"<b style='color:{col}'>{verdict}</b><br><br>" + "".join(lines))
        self.rule_evaluated.emit("sigma_stage1", title, raw, tp, fn, fp, passed)
