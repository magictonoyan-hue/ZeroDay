"""DFIR Evidence Board (QGraphicsScene) & Incident Report generator with A/B/C grading."""
from __future__ import annotations

import uuid

from PySide6.QtCore import QLineF, QPointF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QFrame,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE

EVIDENCE_TYPES = ["IP-адрес", "Домен", "Хэш файла", "Фрагмент лога", "Токен", "Уязвимость", "C2-канал"]
MITRE_STAGES = ["Recon", "Initial Access", "Execution", "Persistence", "Exfiltration"]
STAGE_COLORS = {
    "Recon": "#00d2ff",
    "Initial Access": "#ffb800",
    "Execution": "#ff3366",
    "Persistence": "#a855f7",
    "Exfiltration": "#00f59b",
}


class EvidenceCardItem(QGraphicsRectItem):
    def __init__(self, card_id: str, kind: str, value: str, stage: str, on_moved, parent=None) -> None:
        super().__init__(0, 0, 178, 66, parent)
        self.card_id = card_id
        self.kind = kind
        self.value = value
        self.stage = stage
        self._on_moved = on_moved

        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)

        col = QColor(STAGE_COLORS.get(stage, "#00d2ff"))
        self.setBrush(QColor("#111927"))
        self.setPen(QPen(col, 1.8))

        badge = QGraphicsSimpleTextItem(f"[{stage}] · {kind}", self)
        badge.setBrush(col)
        badge.setFont(QFont("DejaVu Sans Mono", 8, QFont.Weight.Bold))
        badge.setPos(8, 7)

        val_text = value if len(value) <= 22 else value[:19] + "..."
        val = QGraphicsSimpleTextItem(val_text, self)
        val.setBrush(QColor(PALETTE["text"]))
        val.setFont(QFont("DejaVu Sans Mono", 9))
        val.setPos(8, 29)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged and self._on_moved:
            self._on_moved()
        return super().itemChange(change, value)


class EvidenceBoardView(QWidget):
    board_saved = Signal(str, list, list)
    report_submitted = Signal(dict)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.board_id = "default_dfir"
        self._cards: dict[str, EvidenceCardItem] = {}
        self._edges: list[tuple[str, str]] = []
        self._edge_items: list[QGraphicsLineItem] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("EVIDENCE BOARD // DFIR РАССЛЕДОВАНИЕ & INCIDENT REPORT")
        title.setObjectName("sectionTitle")
        self.grade_lbl = QLabel("Оценка: —")
        self.grade_lbl.setStyleSheet(f"color: {PALETTE['amber']}; font-weight: bold;")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.grade_lbl)
        root.addLayout(hdr)

        tabs = QTabWidget()
        tabs.addTab(self._build_board_tab(), "Доска улик (MITRE ATT&CK)")
        tabs.addTab(self._build_report_tab(), "Incident Report (Отчёт)")
        root.addWidget(tabs, 1)

    def _build_board_tab(self) -> QWidget:
        page = QWidget()
        pl = QVBoxLayout(page)
        pl.setContentsMargins(8, 8, 8, 8)
        pl.setSpacing(8)

        ctrl = QHBoxLayout()
        self.kind_combo = QComboBox()
        self.kind_combo.addItems(EVIDENCE_TYPES)
        self.stage_combo = QComboBox()
        self.stage_combo.addItems(MITRE_STAGES)
        self.val_edit = QLineEdit()
        self.val_edit.setPlaceholderText("Значение улики (например: 185.12.4.9, SHA256, SQLi /item)...")
        add_btn = QPushButton("+ Добавить")
        add_btn.setObjectName("runBtn")
        add_btn.clicked.connect(self._add_from_form)
        link_btn = QPushButton("Связать 2 выделенные")
        link_btn.setObjectName("verifyBtn")
        link_btn.clicked.connect(self._link_selected)
        save_btn = QPushButton("Сохранить доску")
        save_btn.clicked.connect(self._emit_save)
        clear_btn = QPushButton("Очистить")
        clear_btn.clicked.connect(self._clear_board)

        ctrl.addWidget(self.kind_combo)
        ctrl.addWidget(self.stage_combo)
        ctrl.addWidget(self.val_edit, 1)
        ctrl.addWidget(add_btn)
        ctrl.addWidget(link_btn)
        ctrl.addWidget(save_btn)
        ctrl.addWidget(clear_btn)
        pl.addLayout(ctrl)

        self.scene = QGraphicsScene(0, 0, 1000, 520)
        self.scene.setBackgroundBrush(QColor("#060a10"))
        self.view = QGraphicsView(self.scene)
        self.view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.view.setStyleSheet(f"border: 1px solid {PALETTE['border']};")
        pl.addWidget(self.view, 1)
        return page

    def _build_report_tab(self) -> QWidget:
        page = QWidget()
        pl = QVBoxLayout(page)
        pl.setContentsMargins(12, 12, 12, 12)
        pl.setSpacing(8)

        form = QFormLayout()
        self.rep_entry = QLineEdit()
        self.rep_entry.setPlaceholderText("Например: POST /login или открытый порт 8080")
        self.rep_nodes = QLineEdit()
        self.rep_nodes.setPlaceholderText("Например: web.lab.local, auth-db")
        self.rep_root = QPlainTextEdit()
        self.rep_root.setMaximumHeight(68)
        self.rep_iocs = QPlainTextEdit()
        self.rep_iocs.setMaximumHeight(60)
        self.rep_patches = QPlainTextEdit()
        self.rep_patches.setMaximumHeight(60)
        self.rep_recs = QPlainTextEdit()
        self.rep_recs.setMaximumHeight(60)

        form.addRow("Точка входа:", self.rep_entry)
        form.addRow("Затронутые узлы:", self.rep_nodes)
        form.addRow("Корневая причина:", self.rep_root)
        form.addRow("IOC (IP/хэши/домены):", self.rep_iocs)
        form.addRow("Применённые патчи:", self.rep_patches)
        form.addRow("Рекомендации:", self.rep_recs)
        pl.addLayout(form)

        row = QHBoxLayout()
        sub_btn = QPushButton("✓ Оценить и сохранить Incident Report")
        sub_btn.setObjectName("runBtn")
        sub_btn.clicked.connect(self._submit_report)
        row.addWidget(sub_btn)
        self.rep_status = QLabel("")
        row.addWidget(self.rep_status, 1)
        pl.addLayout(row)
        pl.addStretch()
        return page

    def add_evidence_card(self, kind: str, value: str, stage: str = "Recon", x: float | None = None, y: float | None = None, card_id: str | None = None) -> str:
        cid = card_id or uuid.uuid4().hex[:8]
        item = EvidenceCardItem(cid, kind, value, stage, self._redraw_edges)
        if x is None or y is None:
            idx = len(self._cards)
            x = 40 + (idx % 4) * 210
            y = 40 + (idx // 4) * 95
        item.setPos(x, y)
        self.scene.addItem(item)
        self._cards[cid] = item
        return cid

    def load_board(self, nodes: list[dict], edges: list[dict]) -> None:
        self._clear_board(emit=False)
        for n in nodes:
            self.add_evidence_card(n["kind"], n["value"], n["stage"], n.get("x"), n.get("y"), n["id"])
        for e in edges:
            if e["src"] in self._cards and e["dst"] in self._cards:
                self._edges.append((e["src"], e["dst"]))
        self._redraw_edges()

    def _add_from_form(self) -> None:
        val = self.val_edit.text().strip()
        if not val:
            return
        self.val_edit.clear()
        self.add_evidence_card(self.kind_combo.currentText(), val, self.stage_combo.currentText())
        self._emit_save()

    def _link_selected(self) -> None:
        sel = [it for it in self.scene.selectedItems() if isinstance(it, EvidenceCardItem)]
        if len(sel) == 2:
            pair = (sel[0].card_id, sel[1].card_id)
            if pair not in self._edges and (pair[1], pair[0]) not in self._edges:
                self._edges.append(pair)
                self._redraw_edges()
                self._emit_save()

    def _redraw_edges(self) -> None:
        for li in self._edge_items:
            self.scene.removeItem(li)
        self._edge_items.clear()
        pen = QPen(QColor("#1ee3cf"), 2.0, Qt.PenStyle.DashLine)
        for src_id, dst_id in self._edges:
            a = self._cards.get(src_id)
            b = self._cards.get(dst_id)
            if not a or not b:
                continue
            p1 = a.sceneBoundingRect().center()
            p2 = b.sceneBoundingRect().center()
            li = QGraphicsLineItem(QLineF(p1, p2))
            li.setPen(pen)
            li.setZValue(-1)
            self.scene.addItem(li)
            self._edge_items.append(li)

    def _emit_save(self) -> None:
        nodes = [
            {"id": cid, "kind": c.kind, "value": c.value, "stage": c.stage, "x": round(c.pos().x(), 1), "y": round(c.pos().y(), 1)}
            for cid, c in self._cards.items()
        ]
        edges = [{"src": a, "dst": b} for a, b in self._edges]
        self.board_saved.emit(self.board_id, nodes, edges)

    def _clear_board(self, emit: bool = True) -> None:
        self.scene.clear()
        self._cards.clear()
        self._edges.clear()
        self._edge_items.clear()
        if emit:
            self._emit_save()

    def _submit_report(self) -> None:
        fields = {
            "entry_point": self.rep_entry.text().strip(),
            "affected_nodes": self.rep_nodes.text().strip(),
            "root_cause": self.rep_root.toPlainText().strip(),
            "iocs": self.rep_iocs.toPlainText().strip(),
            "patches": self.rep_patches.toPlainText().strip(),
            "recommendations": self.rep_recs.toPlainText().strip(),
        }
        filled = sum(1 for v in fields.values() if len(v) >= 4)
        score = int(round((filled / 6.0) * 70 + min(30, len(self._cards) * 8 + len(self._edges) * 6)))
        grade = "A" if score >= 85 else ("B" if score >= 60 else "C")
        self.grade_lbl.setText(f"Оценка: {grade} ({score}/100)")
        self.rep_status.setText(f"Отчёт сохранён. Итоговая оценка: {grade} ({score}/100)")
        self.rep_status.setStyleSheet(f"color: {PALETTE['green'] if grade == 'A' else PALETTE['amber']}; font-weight: bold;")
        fields["board_id"] = self.board_id
        fields["score"] = score
        fields["grade"] = grade
        self.report_submitted.emit(fields)
