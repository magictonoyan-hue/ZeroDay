"""Security Arsenal UI: tool catalog, cheatsheets, safe sandbox console & HTTP Repeater."""
from __future__ import annotations

import html

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE
from app.core.arsenal_catalog import CATEGORIES, TOOL_MAP, TOOLS, ToolInfo
from app.core.tool_runner import ToolRunner, is_tool_installed


class ArsenalView(QWidget):
    tool_practiced = Signal(str, str, str)  # tool_id, command, achievement_title

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.runner = ToolRunner()
        self._progress: dict[str, dict] = {}
        self._active_tool: ToolInfo = TOOLS[0]

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("ARSENAL // ИНСТРУМЕНТЫ КИБЕРБЕЗОПАСНОСТИ (SAFE SANDBOX)")
        title.setObjectName("sectionTitle")
        self.ach_lbl = QLabel("Освоено инструментов: 0 / 21")
        self.ach_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-weight: bold;")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.ach_lbl)
        root.addLayout(hdr)

        tabs = QTabWidget()
        tabs.addTab(self._build_catalog_tab(), "Инструменты и Cheatsheet")
        tabs.addTab(self._build_repeater_tab(), "HTTP Repeater / Proxy")
        root.addWidget(tabs, 1)

    def _build_catalog_tab(self) -> QWidget:
        page = QWidget()
        pl = QVBoxLayout(page)
        pl.setContentsMargins(8, 8, 8, 8)
        pl.setSpacing(8)

        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("Категория:"))
        self.cat_combo = QComboBox()
        for key, label in CATEGORIES:
            self.cat_combo.addItem(label, key)
        self.cat_combo.currentIndexChanged.connect(self._populate_list)
        filter_row.addWidget(self.cat_combo)

        guard_lbl = QLabel("🛡 Guardrail активен: только локальные цели (127.0.0.1, 10.10.0.*, *.lab.local)")
        guard_lbl.setStyleSheet(f"color: {PALETTE['amber']}; font-size: 11px;")
        filter_row.addStretch()
        filter_row.addWidget(guard_lbl)
        pl.addLayout(filter_row)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.tool_list = QListWidget()
        self.tool_list.setMinimumWidth(250)
        self.tool_list.currentItemChanged.connect(self._on_tool_selected)
        splitter.addWidget(self.tool_list)

        right = QWidget()
        rl = QVBoxLayout(right)
        rl.setContentsMargins(8, 0, 0, 0)
        rl.setSpacing(8)

        self.detail_browser = QTextBrowser()
        self.detail_browser.setMinimumHeight(210)
        rl.addWidget(self.detail_browser, 1)

        # Safe Sandbox Command Console
        cmd_box = QFrame()
        cmd_box.setObjectName("panel")
        cl = QVBoxLayout(cmd_box)
        cl.setContentsMargins(10, 8, 10, 8)
        cl.setSpacing(6)

        cl_lbl = QLabel("УЧЕБНАЯ ЛАБА ИНСТРУМЕНТА (SAFE SANDBOX)")
        cl_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 11px; font-weight: bold;")
        cl.addWidget(cl_lbl)

        row = QHBoxLayout()
        self.cmd_edit = QLineEdit()
        self.cmd_edit.returnPressed.connect(self._run_sandbox_cmd)
        run_btn = QPushButton("▶ ЗАПУСТИТЬ ЛАБУ")
        run_btn.setObjectName("runBtn")
        run_btn.clicked.connect(self._run_sandbox_cmd)
        load_btn = QPushButton("Пример команды")
        load_btn.clicked.connect(lambda: self.cmd_edit.setText(self._active_tool.sample_cmd))
        row.addWidget(self.cmd_edit, 1)
        row.addWidget(load_btn)
        row.addWidget(run_btn)
        cl.addLayout(row)

        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setMinimumHeight(150)
        self.console.setStyleSheet(f"background-color: #05080c; color: {PALETTE['green']}; font-size: 12px;")
        cl.addWidget(self.console)

        rl.addWidget(cmd_box, 1)
        splitter.addWidget(right)
        splitter.setSizes([270, 760])
        pl.addWidget(splitter, 1)

        self._populate_list()
        return page

    def _build_repeater_tab(self) -> QWidget:
        page = QWidget()
        pl = QVBoxLayout(page)
        pl.setContentsMargins(10, 10, 10, 10)
        pl.setSpacing(8)

        info = QLabel("Упрощённый HTTP Repeater (аналог Burp Suite) — только против локального учебного стенда `web.lab.local`.")
        info.setObjectName("muted")
        pl.addWidget(info)

        top = QHBoxLayout()
        self.rep_method = QComboBox()
        self.rep_method.addItems(["GET", "POST", "PUT", "DELETE"])
        self.rep_method.setFixedWidth(90)
        self.rep_url = QLineEdit("http://web.lab.local/api/status")
        send_btn = QPushButton("▸ ОТПРАВИТЬ ЗАПРОС")
        send_btn.setObjectName("verifyBtn")
        send_btn.clicked.connect(self._send_repeater)
        top.addWidget(self.rep_method)
        top.addWidget(self.rep_url, 1)
        top.addWidget(send_btn)
        pl.addLayout(top)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        req_frame = QFrame()
        req_frame.setObjectName("panel")
        rql = QVBoxLayout(req_frame)
        rql.setContentsMargins(8, 8, 8, 8)
        rql.addWidget(QLabel("Заголовки (Headers):"))
        self.rep_headers = QPlainTextEdit("Host: web.lab.local\nUser-Agent: ATX-Repeater/1.0\nAccept: application/json\n")
        self.rep_headers.setMaximumHeight(120)
        rql.addWidget(self.rep_headers)
        rql.addWidget(QLabel("Тело запроса (Body):"))
        self.rep_body = QPlainTextEdit("")
        rql.addWidget(self.rep_body, 1)
        splitter.addWidget(req_frame)

        resp_frame = QFrame()
        resp_frame.setObjectName("panel")
        rpl = QVBoxLayout(resp_frame)
        rpl.setContentsMargins(8, 8, 8, 8)
        rpl.addWidget(QLabel("Ответ сервера (Response):"))
        self.rep_response = QPlainTextEdit()
        self.rep_response.setReadOnly(True)
        self.rep_response.setStyleSheet(f"background-color: #05080c; color: {PALETTE['cyan']}; font-size: 12px;")
        rpl.addWidget(self.rep_response, 1)
        splitter.addWidget(resp_frame)

        pl.addWidget(splitter, 1)
        return page

    def set_progress(self, progress: dict[str, dict]) -> None:
        self._progress = progress
        done = sum(1 for v in progress.values() if v.get("completed"))
        self.ach_lbl.setText(f"Освоено инструментов: {done} / {len(TOOLS)}")
        self._populate_list()

    def _populate_list(self) -> None:
        cat = str(self.cat_combo.currentData() or "all")
        cur_id = self._active_tool.id if self._active_tool else ""
        self.tool_list.blockSignals(True)
        self.tool_list.clear()
        sel_row = 0
        for tool in TOOLS:
            if cat != "all" and tool.category != cat:
                continue
            done = bool(self._progress.get(tool.id, {}).get("completed"))
            prefix = "✓ " if done else "○ "
            item = QListWidgetItem(f"{prefix}{tool.name}  [{tool.level}]")
            item.setData(Qt.ItemDataRole.UserRole, tool.id)
            self.tool_list.addItem(item)
            if tool.id == cur_id:
                sel_row = self.tool_list.count() - 1
        self.tool_list.blockSignals(False)
        if self.tool_list.count() > 0:
            self.tool_list.setCurrentRow(sel_row)
            self._on_tool_selected(self.tool_list.currentItem(), None)

    def _on_tool_selected(self, current: QListWidgetItem | None, _prev: QListWidgetItem | None) -> None:
        if not current:
            return
        tid = str(current.data(Qt.ItemDataRole.UserRole))
        tool = TOOL_MAP.get(tid)
        if not tool:
            return
        self._active_tool = tool
        installed = is_tool_installed(tool.binary)
        st_badge = (
            f"<span style='color:{PALETTE['green']}'>● Установлен в системе</span>"
            if installed
            else f"<span style='color:{PALETTE['cyan']}'>● Доступен в симуляции (безопасная песочница)</span>"
        )
        done = bool(self._progress.get(tool.id, {}).get("completed"))
        prog_badge = (
            f" &nbsp;·&nbsp; <span style='color:{PALETTE['green']}'>✓ Освоен</span>"
            if done
            else f" &nbsp;·&nbsp; <span style='color:{PALETTE['text_muted']}'>Не освоен</span>"
        )
        flags_html = "".join(
            f"<tr><td style='color:{PALETTE['amber']};padding:2px 10px 2px 0;'><code>{html.escape(f)}</code></td>"
            f"<td style='color:{PALETTE['text']}'>{html.escape(d)}</td></tr>"
            for f, d in tool.flags
        )
        self.detail_browser.setHtml(
            f"""
            <div style="font-size:13px;line-height:1.5;">
                <h3 style="color:{PALETTE['cyan']};margin:0 0 4px 0;">{html.escape(tool.name)}</h3>
                <div style="font-size:11px;margin-bottom:8px;">{st_badge}{prog_badge} &nbsp;·&nbsp; {html.escape(tool.stage_ref)}</div>
                <p><b>Назначение:</b> {html.escape(tool.summary)}</p>
                <p style="color:{PALETTE['text_muted']};">{html.escape(tool.deep_dive)}</p>
                <h4 style="color:{PALETTE['amber']};margin:8px 0 4px 0;">CHEATSHEET (основные флаги)</h4>
                <table>{flags_html}</table>
                <p style="margin-top:8px;"><b>Пример команды:</b> <code style="color:{PALETTE['green']}">{html.escape(tool.sample_cmd)}</code></p>
            </div>
            """
        )
        self.cmd_edit.setText(tool.sample_cmd)

    def _run_sandbox_cmd(self) -> None:
        cmd = self.cmd_edit.text().strip()
        res = self.runner.execute(cmd)
        color = PALETTE["green"] if res.allowed else PALETTE["red"]
        prefix = "✓" if res.allowed else "✗"
        self.console.setPlainText(f"{prefix} {res.output}" + (f"\n\n{res.hint}" if res.hint else ""))
        self.console.setStyleSheet(f"background-color: #05080c; color: {color}; font-size: 12px;")
        if res.allowed:
            self.tool_practiced.emit(self._active_tool.id, cmd, f"Освоен инструмент: {self._active_tool.name}")

    def _send_repeater(self) -> None:
        ok, resp = self.runner.send_http_repeater(
            self.rep_method.currentText(),
            self.rep_url.text().strip(),
            self.rep_headers.toPlainText(),
            self.rep_body.toPlainText(),
        )
        self.rep_response.setPlainText(resp)
        col = PALETTE["cyan"] if ok else PALETTE["red"]
        self.rep_response.setStyleSheet(f"background-color: #05080c; color: {col}; font-size: 12px;")
        if ok:
            self.tool_practiced.emit("curl", f"HTTP Repeater {self.rep_method.currentText()} {self.rep_url.text()}", "Практика HTTP Repeater")
