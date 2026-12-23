"""My Toolkit view: player's reusable script library backed by data/my_toolkit/ + SQLite."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from app.config import DATA_DIR, PALETTE

TOOLKIT_DIR = DATA_DIR / "my_toolkit"


class ToolkitView(QWidget):
    script_executed = Signal(str)  # script_id

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        TOOLKIT_DIR.mkdir(parents=True, exist_ok=True)
        self._scripts: list[dict] = []
        self._active: dict | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("MY TOOLKIT // ЛИЧНАЯ БИБЛИОТЕКА СКРИПТОВ (~/my_toolkit/)")
        title.setObjectName("sectionTitle")
        self.dir_lbl = QLabel(f"Папка: {TOOLKIT_DIR}")
        self.dir_lbl.setObjectName("muted")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.dir_lbl)
        root.addLayout(hdr)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.list_w = QListWidget()
        self.list_w.setMinimumWidth(260)
        self.list_w.currentItemChanged.connect(self._on_selected)
        splitter.addWidget(self.list_w)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(8, 0, 0, 0)
        rl.setSpacing(8)

        self.meta_lbl = QLabel("Сохраняй свои решения из Code IDE кнопкой «В My Toolkit».")
        self.meta_lbl.setWordWrap(True)
        self.meta_lbl.setStyleSheet(f"color: {PALETTE['cyan']};")
        rl.addWidget(self.meta_lbl)

        self.code_view = QPlainTextEdit()
        self.code_view.setReadOnly(True)
        rl.addWidget(self.code_view, 1)

        btn_row = QHBoxLayout()
        run_btn = QPushButton("▶ ЗАПУСТИТЬ СКРИПТ")
        run_btn.setObjectName("runBtn")
        run_btn.clicked.connect(self._run_selected)
        btn_row.addWidget(run_btn)
        btn_row.addStretch()
        rl.addLayout(btn_row)

        self.out_view = QPlainTextEdit()
        self.out_view.setReadOnly(True)
        self.out_view.setMaximumHeight(120)
        self.out_view.setStyleSheet(f"background-color: #05080c; color: {PALETTE['green']}; font-size: 12px;")
        rl.addWidget(self.out_view)

        splitter.addWidget(right)
        splitter.setSizes([270, 720])
        root.addWidget(splitter, 1)

    def refresh(self, scripts: list[dict]) -> None:
        self._scripts = scripts
        self.list_w.clear()
        for s in scripts:
            item = QListWidgetItem(f"{s['name']}  (v{s['version']} · {s['uses_count']} зап.)")
            item.setData(Qt.ItemDataRole.UserRole, s["script_id"])
            self.list_w.addItem(item)
        if scripts:
            self.list_w.setCurrentRow(0)

    def _on_selected(self, current: QListWidgetItem | None, _prev: QListWidgetItem | None) -> None:
        if not current:
            return
        sid = str(current.data(Qt.ItemDataRole.UserRole))
        found = next((s for s in self._scripts if s["script_id"] == sid), None)
        if not found:
            return
        self._active = found
        self.meta_lbl.setText(
            f"<b>{found['name']}</b> · v{found['version']} · Теги: {found['tags'] or '—'} · "
            f"Использований: {found['uses_count']} · Сэкономлено: ~{found['saved_minutes']} мин<br>"
            f"<span style='color:{PALETTE['text_muted']}'>{found['description']}</span>"
        )
        self.code_view.setPlainText(found["code"])

    def _run_selected(self) -> None:
        if not self._active:
            return
        TOOLKIT_DIR.mkdir(parents=True, exist_ok=True)
        path = TOOLKIT_DIR / self._active["filename"]
        path.write_text(self._active["code"], encoding="utf-8")
        cmd = ["bash", str(path)] if path.suffix == ".sh" else [sys.executable, str(path)]
        try:
            proc = subprocess.run(cmd, cwd=str(TOOLKIT_DIR), capture_output=True, text=True, timeout=8)
            out = (proc.stdout + proc.stderr).strip() or f"(завершено с кодом {proc.returncode})"
            self.out_view.setPlainText(out)
        except Exception as exc:
            self.out_view.setPlainText(f"Ошибка запуска: {exc}")
        self.script_executed.emit(self._active["script_id"])
