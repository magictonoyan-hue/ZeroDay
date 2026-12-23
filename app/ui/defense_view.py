"""Real-Time Red vs Blue Defense View with live NetMap attack impulses & Uptime bar."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE
from app.core.attack_simulator import AttackWave, build_scenario_waves


class NetMapCanvas(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(210)
        self.active_wave: AttackWave | None = None
        self.blocked_indices: set[int] = set()
        self.phase: float = 0.0

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor("#060a10"))

        nodes = [
            ("attacker", w * 0.14, h * 0.50, "BOT / SRC", PALETTE["red"]),
            ("firewall", w * 0.40, h * 0.50, "FIREWALL", PALETTE["amber"]),
            ("web", w * 0.66, h * 0.30, "web.lab.local", PALETTE["cyan"]),
            ("auth", w * 0.66, h * 0.72, "auth-gw / db", PALETTE["green"]),
            ("soc", w * 0.88, h * 0.50, "ATX-SOC", PALETTE["teal"] if "teal" in PALETTE else PALETTE["cyan"]),
        ]
        pos = {nid: (nx, ny) for nid, nx, ny, _, _ in nodes}

        # Links
        links = [("attacker", "firewall"), ("firewall", "web"), ("firewall", "auth"), ("web", "soc"), ("auth", "soc")]
        p.setPen(QPen(QColor("#1e2d40"), 2))
        for a, b in links:
            p.drawLine(QPointF(*pos[a]), QPointF(*pos[b]))

        # Animated attack pulse along active route
        if self.active_wave is not None:
            is_blocked = self.active_wave.index in self.blocked_indices
            src = pos["attacker"]
            dst = pos["firewall"] if is_blocked else (pos["web"] if "web" in self.active_wave.target else pos["auth"])
            t = self.phase % 1.0
            px = src[0] + (dst[0] - src[0]) * t
            py = src[1] + (dst[1] - src[1]) * t
            col = QColor(PALETTE["green"] if is_blocked else PALETTE["red"])
            p.setPen(QPen(col, 2.2))
            p.drawLine(QPointF(*src), QPointF(px, py))
            p.setBrush(col)
            p.drawEllipse(QPointF(px, py), 6, 6)

        # Draw nodes
        p.setFont(QFont("DejaVu Sans Mono", 9, QFont.Weight.Bold))
        for _nid, nx, ny, label, col_hex in nodes:
            col = QColor(col_hex)
            rect = QRectF(nx - 58, ny - 22, 116, 44)
            p.setBrush(QColor("#0d1522"))
            p.setPen(QPen(col, 1.8))
            p.drawRoundedRect(rect, 6, 6)
            p.setPen(col)
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, label)


class DefenseView(QWidget):
    defense_finished = Signal(bool, float, int, int)  # won, uptime_left, blocked, total

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._difficulty = "zero"
        self._waves: list[AttackWave] = []
        self._wave_idx = 0
        self._blocked: set[int] = set()
        self._uptime = 100.0
        self._running = False
        self._paused = False

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        hdr = QHBoxLayout()
        title = QLabel("LIVE DEFENSE // RED VS BLUE (NETMAP В РЕАЛЬНОМ ВРЕМЕНИ)")
        title.setObjectName("sectionTitle")
        self.uptime_bar = QProgressBar()
        self.uptime_bar.setMaximum(100)
        self.uptime_bar.setValue(100)
        self.uptime_bar.setFixedWidth(220)
        self.uptime_bar.setFormat("Uptime: 100%")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(self.uptime_bar)
        root.addLayout(hdr)

        ctrl = QHBoxLayout()
        self.start_btn = QPushButton("▶ Запустить волну атаки")
        self.start_btn.setObjectName("dangerBtn")
        self.start_btn.clicked.connect(self.start_scenario)
        self.pause_btn = QPushButton("Пауза")
        self.pause_btn.clicked.connect(self._toggle_pause)
        self.status_lbl = QLabel("Готов к запуску сценария защиты.")
        self.status_lbl.setStyleSheet(f"color: {PALETTE['cyan']};")
        ctrl.addWidget(self.start_btn)
        ctrl.addWidget(self.pause_btn)
        ctrl.addWidget(self.status_lbl, 1)
        root.addLayout(ctrl)

        self.netmap = NetMapCanvas()
        root.addWidget(self.netmap, 1)

        # Defense action buttons
        act_row = QHBoxLayout()
        for label, key in (
            ("🛡 iptables DROP (IP)", "firewall_ip"),
            ("⏱ Включить Rate Limit", "rate_limit"),
            ("🩹 SQLi Param Patch", "sqli_patch"),
            ("🔒 Блок Egress 8443", "egress_block"),
        ):
            b = QPushButton(label)
            b.setObjectName("verifyBtn")
            b.clicked.connect(lambda _=False, k=key: self.apply_countermeasure(k))
            act_row.addWidget(b)
        root.addLayout(act_row)

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(130)
        self.log_box.setStyleSheet(f"background-color: #05080c; color: {PALETTE['amber']}; font-size: 12px;")
        root.addWidget(self.log_box)

    def set_difficulty(self, difficulty: str) -> None:
        self._difficulty = difficulty

    def start_scenario(self) -> None:
        self._waves = build_scenario_waves(self._difficulty)
        self._wave_idx = 0
        self._blocked.clear()
        self._uptime = 100.0
        self._running = True
        self._paused = False
        self.log_box.clear()
        self.netmap.blocked_indices = self._blocked
        self.netmap.active_wave = self._waves[0]
        self.log_box.appendPlainText(self._waves[0].log_line)
        self.status_lbl.setText(f"Волна 1/{len(self._waves)}: {self._waves[0].name} ({self._waves[0].src_ip})")
        self.uptime_bar.setValue(100)
        self.uptime_bar.setFormat("Uptime: 100%")
        self._timer.start(100)

    def stop_scenario(self) -> None:
        self._running = False
        self._timer.stop()
        self.netmap.active_wave = None
        self.netmap.update()

    def _toggle_pause(self) -> None:
        if not self._running:
            return
        self._paused = not self._paused
        self.pause_btn.setText("Продолжить" if self._paused else "Пауза")

    def apply_countermeasure(self, key: str) -> None:
        if not self._running or self._wave_idx >= len(self._waves):
            return
        wave = self._waves[self._wave_idx]
        if wave.countermeasure == key:
            self._blocked.add(wave.index)
            self.log_box.appendPlainText(f"[OK] Волна '{wave.name}' остановлена мерой: {key}!")
            self._wave_idx += 1
            if self._wave_idx >= len(self._waves):
                self._finish(True)
            else:
                nw = self._waves[self._wave_idx]
                self.netmap.active_wave = nw
                self.log_box.appendPlainText(nw.log_line)
                self.status_lbl.setText(f"Волна {self._wave_idx + 1}/{len(self._waves)}: {nw.name} ({nw.src_ip})")
        else:
            self._uptime = max(0.0, self._uptime - 5.0)
            self.log_box.appendPlainText(f"[MISS] Мера '{key}' не подходит против '{wave.name}'. Uptime -5%!")

    def _tick(self) -> None:
        if not self._running or self._paused:
            return
        self.netmap.phase += 0.08
        if self._wave_idx < len(self._waves):
            wave = self._waves[self._wave_idx]
            if wave.index not in self._blocked:
                self._uptime = max(0.0, self._uptime - wave.damage_per_sec * 0.1)
        self.uptime_bar.setValue(int(round(self._uptime)))
        self.uptime_bar.setFormat(f"Uptime: {int(round(self._uptime))}%")
        self.netmap.update()
        if self._uptime <= 0.0:
            self._finish(False)

    def _finish(self, won: bool) -> None:
        self._running = False
        self._timer.stop()
        msg = (
            f"✓ ВСЕ ВОЛНЫ ОТРАЖЕНЫ! Итоговый Uptime: {int(round(self._uptime))}%"
            if won
            else "✗ Сервис упал (Uptime 0%). Попробуй ещё раз — читай логи волн!"
        )
        self.status_lbl.setText(msg)
        self.log_box.appendPlainText(msg)
        self.defense_finished.emit(won, self._uptime, len(self._blocked), len(self._waves))
