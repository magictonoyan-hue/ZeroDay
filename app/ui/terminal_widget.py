"""Embedded real terminal widget operating in the mission's isolated workspace."""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[mK]")


class TerminalWidget(QWidget):
    """Real shell command runner scoped inside the isolated mission workspace."""

    verify_requested = Signal()
    send_evidence_requested = Signal(str)
    command_executed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.workspace_root: Path = Path.cwd()
        self.cwd: Path = Path.cwd()
        self._history: list[str] = []
        self._hist_idx: int = -1

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel("LAB / TERMINAL (изолированная рабочая папка)")
        title.setObjectName("sectionTitle")
        self.cwd_lbl = QLabel("cwd: .")
        self.cwd_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-size: 12px;")
        clear_btn = QPushButton("Очистить")
        clear_btn.clicked.connect(self.clear_output)
        ev_btn = QPushButton("📌 В Evidence Board")
        ev_btn.clicked.connect(self._send_evidence)
        verify_btn = QPushButton("✓ ПРОВЕРИТЬ МИССИЮ")
        verify_btn.setObjectName("verifyBtn")
        verify_btn.clicked.connect(self.verify_requested.emit)
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.cwd_lbl)
        header.addWidget(ev_btn)
        header.addWidget(clear_btn)
        header.addWidget(verify_btn)
        root.addLayout(header)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setStyleSheet(
            f"background-color: #05080c; color: {PALETTE['green']}; "
            f"border: 1px solid {PALETTE['border']}; font-size: 13px;"
        )
        root.addWidget(self.output, 1)

        input_row = QHBoxLayout()
        self.prompt_lbl = QLabel("atx@lab:$")
        self.prompt_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-weight: bold;")
        self.cmd_input = QLineEdit()
        self.cmd_input.setPlaceholderText("Введи реальную Linux-команду (например: ls -la, pwd, cat readme.txt)...")
        self.cmd_input.returnPressed.connect(self._execute_current)
        run_btn = QPushButton("ENTER")
        run_btn.setObjectName("runBtn")
        run_btn.clicked.connect(self._execute_current)
        input_row.addWidget(self.prompt_lbl)
        input_row.addWidget(self.cmd_input, 1)
        input_row.addWidget(run_btn)
        root.addLayout(input_row)

        tip = QLabel("Подсказка: встроенные быстрые команды: `clear`, `pwd`, `ls`, `cd <dir>`, `cat <file>`, `grep`, `chmod`, `python3` и др.")
        tip.setObjectName("muted")
        root.addWidget(tip)

    def keyPressEvent(self, event) -> None:
        if self.cmd_input.hasFocus() and self._history:
            if event.key() == Qt.Key.Key_Up:
                self._hist_idx = max(0, self._hist_idx - 1)
                self.cmd_input.setText(self._history[self._hist_idx])
                return
            if event.key() == Qt.Key.Key_Down:
                self._hist_idx = min(len(self._history), self._hist_idx + 1)
                self.cmd_input.setText("" if self._hist_idx == len(self._history) else self._history[self._hist_idx])
                return
        super().keyPressEvent(event)

    def set_workspace(self, workspace: Path, banner: str = "") -> None:
        self.workspace_root = workspace.resolve()
        self.cwd = self.workspace_root
        self._update_cwd_label()
        self.output.clear()
        if banner:
            self._append(banner + "\n")
        self._append(f"[ATX-OS] Рабочая папка лаборатории: {self.workspace_root}\n")
        self._append("[ATX-OS] Введи `ls -la` чтобы осмотреть файлы миссии.\n\n")

    def _update_cwd_label(self) -> None:
        try:
            rel = self.cwd.relative_to(self.workspace_root)
            shown = "." if str(rel) == "." else f"./{rel}"
        except ValueError:
            shown = str(self.cwd)
        self.cwd_lbl.setText(f"cwd: {shown}")
        self.prompt_lbl.setText(f"atx@lab:{shown}$")

    def clear_output(self) -> None:
        self.output.clear()

    def _send_evidence(self) -> None:
        sel = self.output.textCursor().selectedText().strip()
        if not sel:
            lines = [ln.strip() for ln in self.output.toPlainText().splitlines() if ln.strip()]
            sel = lines[-1][:64] if lines else "terminal_artifact"
        self.send_evidence_requested.emit(sel)

    def _append(self, text: str) -> None:
        clean = ANSI_RE.sub("", text)
        cursor = self.output.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(clean)
        self.output.setTextCursor(cursor)
        self.output.ensureCursorVisible()

    def run_command(self, cmd: str) -> None:
        cmd = cmd.strip()
        if not cmd:
            return
        self._history.append(cmd)
        self._hist_idx = len(self._history)
        self._append(f"{self.prompt_lbl.text()} {cmd}\n")
        self.command_executed.emit(cmd)

        if cmd == "clear":
            self.output.clear()
            return

        # Keep `cd` persistent and sandboxed inside the mission workspace root
        if cmd == "cd" or cmd.startswith("cd "):
            arg = cmd[2:].strip() or "."
            target = (self.workspace_root if arg in ("~", "/") else (self.cwd / arg)).resolve()
            if not target.exists() or not target.is_dir():
                self._append(f"bash: cd: {arg}: Нет такого файла или каталога\n")
            elif self.workspace_root not in target.parents and target != self.workspace_root:
                self._append("bash: cd: Выход за пределы песочницы лаборатории запрещён.\n")
            else:
                self.cwd = target
                self._update_cwd_label()
            return

        env = os.environ.copy()
        env["TERM"] = "dumb"
        env["PYTHONUTF8"] = "1"
        try:
            proc = subprocess.run(
                ["bash", "-c", cmd],
                cwd=str(self.cwd),
                capture_output=True,
                text=True,
                timeout=10,
                env=env,
            )
            if proc.stdout:
                self._append(proc.stdout)
                if not proc.stdout.endswith("\n"):
                    self._append("\n")
            if proc.stderr:
                self._append(f"[stderr] {proc.stderr}")
                if not proc.stderr.endswith("\n"):
                    self._append("\n")
        except subprocess.TimeoutExpired:
            self._append("[timeout] Команда превысила лимит 10 секунд.\n")
        except Exception as exc:
            self._append(f"[error] {exc}\n")

    def _execute_current(self) -> None:
        cmd = self.cmd_input.text()
        self.cmd_input.clear()
        self.run_command(cmd)
