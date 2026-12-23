"""Real virtual desktop environment (ATX-OS) using QMdiArea, wallpaper, desktop icons & taskbar."""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMdiArea,
    QMdiSubWindow,
    QMenu,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE


class WallpaperMdiArea(QMdiArea):
    """Minimalist dark cyberpunk wallpaper with faint grid and ATX emblem."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setBackground(QColor("#070b12"))

    def paintEvent(self, event) -> None:
        p = QPainter(self.viewport())
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.viewport().width(), self.viewport().height()

        # Deep cyber gradient wallpaper
        bg = QLinearGradient(0, 0, w, h)
        bg.setColorAt(0.0, QColor("#060a11"))
        bg.setColorAt(0.55, QColor("#0b1422"))
        bg.setColorAt(1.0, QColor("#060e16"))
        p.fillRect(self.viewport().rect(), bg)

        # Subtle radial teal glow in center
        glow = QRadialGradient(w * 0.5, h * 0.45, max(w, h) * 0.48)
        glow.setColorAt(0.0, QColor(0, 210, 255, 22))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(self.viewport().rect(), glow)

        # Clean faint coordinate grid
        p.setPen(QPen(QColor(30, 50, 74, 48), 1))
        step = 44
        for x in range(0, w, step):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, step):
            p.drawLine(0, y, w, y)

        # Watermark ATX emblem
        p.setPen(QColor(0, 210, 255, 34))
        p.setFont(QFont("DejaVu Sans Mono", 64, QFont.Weight.Bold))
        p.drawText(QRectF(0, 0, w, h - 20), Qt.AlignmentFlag.AlignCenter, "ATX")
        p.setPen(QColor(0, 245, 155, 42))
        p.setFont(QFont("DejaVu Sans Mono", 11, QFont.Weight.Bold))
        p.drawText(QRectF(0, 62, w, h), Qt.AlignmentFlag.AlignCenter, "ZERO-DAY PROTOCOL  //  TERMINAL NOIR DESKTOP")
        p.end()
        super().paintEvent(event)


class DesktopIcon(QPushButton):
    """Desktop shortcut button launched with double-click (or single-click if preferred)."""

    launched = Signal(str)

    def __init__(self, app_id: str, icon: str, label: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.app_id = app_id
        self.setText(f"{icon}\n{label}")
        self.setFixedSize(84, 68)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(
            "QPushButton { background: rgba(13, 18, 26, 130); border: 1px solid transparent; "
            "border-radius: 7px; color: #dce6f2; font-size: 11px; padding: 4px; }"
            "QPushButton:hover { background: rgba(27, 38, 54, 190); border: 1px solid #00d2ff; color: #00d2ff; }"
        )
        self.setToolTip(f"Двойной клик — открыть {label}")

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.launched.emit(self.app_id)
        super().mouseDoubleClickEvent(event)


class ATXDesktopWidget(QWidget):
    """Complete virtual OS Desktop: wallpaper, icons, floating MDI windows & bottom Taskbar."""

    stand_up_requested = Signal()
    language_toggle_requested = Signal()
    settings_requested = Signal()
    palette_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._apps: dict[str, tuple[str, QWidget]] = {}       # app_id -> (title, widget)
        self._subwindows: dict[str, QMdiSubWindow] = {}       # app_id -> QMdiSubWindow
        self._task_buttons: dict[str, QPushButton] = {}       # app_id -> taskbar button

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Desktop Area (Icons rail on left + MDI floating windows)
        desk_row = QHBoxLayout()
        desk_row.setContentsMargins(0, 0, 0, 0)
        desk_row.setSpacing(0)

        self.mdi = WallpaperMdiArea()
        desk_row.addWidget(self.mdi, 1)

        # Overlay container for desktop shortcut icons pinned on the left side
        self._icon_panel = QWidget(self.mdi)
        self._icon_panel.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._icon_panel.setStyleSheet("background: transparent;")
        ip_l = QVBoxLayout(self._icon_panel)
        ip_l.setContentsMargins(12, 12, 6, 12)
        ip_l.setSpacing(8)

        shortcuts = [
            ("terminal", ">_", "Terminal"),
            ("missions", "◈", "Missions"),
            ("ide", "</>", "Code IDE"),
            ("arsenal", "⇄", "Proxy/Tools"),
            ("defense", "◉", "NetMap"),
            ("toolkit", "⌂", "Files"),
            ("vex", "✦", "VEX Notes"),
            ("bounty", "✉", "Bounty Mail"),
        ]
        for app_id, ico, label in shortcuts:
            ic = DesktopIcon(app_id, ico, label, self._icon_panel)
            ic.launched.connect(self.open_app)
            ip_l.addWidget(ic)
        ip_l.addStretch()
        self._icon_panel.setFixedWidth(104)
        self._icon_panel.move(0, 0)

        root.addLayout(desk_row, 1)

        # Bottom Taskbar / Dock (44px)
        self.taskbar = QFrame()
        self.taskbar.setFixedHeight(44)
        self.taskbar.setStyleSheet(
            f"QFrame {{ background-color: rgba(11, 16, 24, 245); border-top: 1px solid {PALETTE['border_bright']}; }}"
        )
        tb = QHBoxLayout(self.taskbar)
        tb.setContentsMargins(10, 4, 12, 4)
        tb.setSpacing(8)

        self.start_btn = QPushButton("▸ ATX")
        self.start_btn.setObjectName("verifyBtn")
        self.start_btn.setFixedHeight(30)
        self.start_btn.clicked.connect(self._show_start_menu)
        tb.addWidget(self.start_btn)

        # Open window buttons container
        self.tasks_layout = QHBoxLayout()
        self.tasks_layout.setSpacing(4)
        tb.addLayout(self.tasks_layout)
        tb.addStretch()

        # System Tray
        self.tray_xp = QLabel("0 XP")
        self.tray_xp.setStyleSheet(f"color: {PALETTE['green']}; font-size: 11px; font-weight: bold;")
        self.tray_cr = QLabel("0 CR")
        self.tray_cr.setStyleSheet(f"color: {PALETTE['amber']}; font-size: 11px; font-weight: bold;")
        self.tray_trace = QLabel("TRACE 0%")
        self.tray_trace.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 11px;")

        self.lang_btn = QPushButton("RU | EN")
        self.lang_btn.setFixedHeight(26)
        self.lang_btn.setStyleSheet("padding: 2px 8px; font-size: 10px;")
        self.lang_btn.clicked.connect(self.language_toggle_requested.emit)

        self.clock_lbl = QLabel(datetime.now().strftime("%H:%M"))
        self.clock_lbl.setStyleSheet(f"color: {PALETTE['text']}; font-size: 11px; font-weight: bold;")

        for w in (self.tray_xp, self.tray_cr, self.tray_trace, self.lang_btn, self.clock_lbl):
            tb.addWidget(w)

        root.addWidget(self.taskbar)

        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(lambda: self.clock_lbl.setText(datetime.now().strftime("%H:%M")))
        self._clock_timer.start(15_000)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._icon_panel.setFixedHeight(max(200, self.mdi.height()))

    def register_app(self, app_id: str, title: str, widget: QWidget) -> None:
        self._apps[app_id] = (title, widget)

    def open_app(self, app_id: str, geometry: tuple[int, int, int, int] | None = None) -> QMdiSubWindow | None:
        if app_id not in self._apps:
            return None
        title, widget = self._apps[app_id]
        if app_id in self._subwindows:
            sub = self._subwindows[app_id]
            if not sub.isVisible():
                sub.setVisible(True)
            sub.showNormal()
            self.mdi.setActiveSubWindow(sub)
            if geometry:
                sub.setGeometry(*geometry)
            self._rebuild_task_buttons()
            return sub

        sub = QMdiSubWindow()
        sub.setWindowTitle(title)
        sub.setWidget(widget)
        widget.setVisible(True)
        widget.show()
        sub.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)
        sub.setStyleSheet(
            f"QMdiSubWindow {{ background-color: {PALETTE['panel']}; border: 1px solid {PALETTE['border_bright']}; border-radius: 6px; }}"
        )
        self.mdi.addSubWindow(sub)
        self._subwindows[app_id] = sub
        if geometry:
            sub.setGeometry(*geometry)
        else:
            offset = (len(self._subwindows) - 1) * 24
            sub.setGeometry(120 + offset, 26 + offset, 760, 480)
        sub.show()
        self.mdi.setActiveSubWindow(sub)
        self._rebuild_task_buttons()
        return sub

    def open_mission_pair(self, primary_app_id: str = "terminal") -> None:
        """Automatically tile primary workspace (60% left) + Mission Guide (40% right)."""
        desk_w = max(860, self.mdi.width())
        desk_h = max(480, self.mdi.height())
        left_x = 114
        usable_w = max(620, desk_w - left_x - 16)
        left_w = int(usable_w * 0.60)
        right_w = usable_w - left_w - 10
        h = desk_h - 24
        self.open_app(primary_app_id, (left_x, 12, left_w, h))
        self.open_app("guide", (left_x + left_w + 10, 12, right_w, h))

    def _rebuild_task_buttons(self) -> None:
        while self.tasks_layout.count():
            it = self.tasks_layout.takeAt(0)
            w = it.widget()
            if w:
                w.setParent(None)
                w.deleteLater()
        self._task_buttons.clear()
        for app_id, sub in self._subwindows.items():
            if not sub.isVisible():
                continue
            title = self._apps[app_id][0]
            btn = QPushButton(title[:16])
            btn.setFixedHeight(28)
            btn.clicked.connect(lambda _=False, aid=app_id: self.open_app(aid))
            self.tasks_layout.addWidget(btn)
            self._task_buttons[app_id] = btn

    def _show_start_menu(self) -> None:
        menu = QMenu(self)
        menu.setStyleSheet(
            f"QMenu {{ background-color: {PALETTE['panel']}; border: 1px solid {PALETTE['border_bright']}; padding: 4px; }}"
            f"QMenu::item {{ padding: 6px 18px; border-radius: 3px; }}"
            f"QMenu::item:selected {{ background-color: {PALETTE['panel_alt']}; color: {PALETTE['cyan']}; }}"
        )
        for app_id, (title, _) in self._apps.items():
            act = menu.addAction(title)
            act.triggered.connect(lambda _=False, aid=app_id: self.open_app(aid))
        menu.addSeparator()
        p_act = menu.addAction("⌘ Палитра команд (Ctrl+K)")
        p_act.triggered.connect(self.palette_requested.emit)
        s_act = menu.addAction("⚙ Настройки и темы")
        s_act.triggered.connect(self.settings_requested.emit)
        menu.addSeparator()
        r_act = menu.addAction("← Встать из-за ПК (Room View)")
        r_act.triggered.connect(self.stand_up_requested.emit)
        pos = self.start_btn.mapToGlobal(self.start_btn.rect().topLeft())
        menu.exec(pos - menu.sizeHint().height() * QPointF(0, 1).toPoint())

    def update_tray(self, xp: int, cr: int, trace: int) -> None:
        self.tray_xp.setText(f"{xp} XP")
        self.tray_cr.setText(f"{cr} CR")
        col = PALETTE["red"] if trace >= 70 else (PALETTE["amber"] if trace >= 35 else PALETTE["cyan"])
        self.tray_trace.setText(f"TRACE {trace}%")
        self.tray_trace.setStyleSheet(f"color: {col}; font-size: 11px; font-weight: bold;")
