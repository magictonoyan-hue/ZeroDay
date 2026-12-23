"""Interactive Minimalist Sci-Fi / Terminal Noir Room View with parallax and cinematic lighting."""
from __future__ import annotations

import math
import random
import time

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE
from app.core.life import (
    SKY_PALETTES,
    TIME_LABELS,
    RoomUnlocks,
    compute_room_unlocks,
)
from app.ui.character_renderer import draw_character


class RoomCanvas(QWidget):
    """High-contrast 2D Terminal Noir room with mouse parallax, rim lighting and ambient animations."""

    enter_pc_ready = Signal()
    action_completed = Signal(str)

    DESK_X = 0.43
    COFFEE_X = 0.71
    BED_X = 0.16
    FLOOR_Y_RATIO = 0.80

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(420)
        self.setMouseTracking(True)

        self.character: dict = {}
        self.room_state: dict = {"time_of_day": "evening", "weather": "rain", "credits": 0}
        self.needs: dict[str, float] = {"energy": 88.0, "focus": 84.0, "mood": 80.0, "caffeine": 25.0}
        self.unlocks: RoomUnlocks = compute_room_unlocks(0, 0, "beginner")
        self.sticker_tools: list[str] = []
        self.gfx_mode: str = "full"  # full | balanced | low
        self.alert_mode: bool = False
        self._lightning_alpha: float = 0.0

        self.char_x: float = 0.34
        self.target_x: float = 0.34
        self.facing: int = 1
        self.anim_state: str = "idle"
        self.pending_action: str = ""
        self.action_timer: float = 0.0
        self.monitor_power: float = 0.55
        self.monitor_booting: bool = False
        self.speech_bubble: str = ""
        self.speech_timer: float = 0.0
        self._hover_zone: str = ""
        self._t: float = 0.0
        self._last_tick: float = time.monotonic()

        # Subtle damped mouse parallax (-1..1)
        self._px_target: float = 0.0
        self._py_target: float = 0.0
        self._px: float = 0.0
        self._py: float = 0.0

        # Pre-seeded rain streaks and delicate coffee steam wisps
        self._rain = [(random.random(), random.random(), 0.55 + random.random() * 0.65) for _ in range(56)]
        self._steam = [(i / 8.0, random.random()) for i in range(8)]

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(33)

    def set_gfx_mode(self, mode: str) -> None:
        self.gfx_mode = mode if mode in ("full", "balanced", "low") else "full"
        interval = 16 if self.gfx_mode == "full" else (33 if self.gfx_mode == "balanced" else 100)
        self._timer.setInterval(interval)

    def set_alert_mode(self, active: bool) -> None:
        self.alert_mode = active
        self.update()

    def pause_animation(self) -> None:
        if self._timer.isActive():
            self._timer.stop()

    def resume_animation(self) -> None:
        self._last_tick = time.monotonic()
        if not self._timer.isActive():
            interval = 16 if self.gfx_mode == "full" else (33 if self.gfx_mode == "balanced" else 100)
            self._timer.start(interval)

    def set_data(self, character: dict, room_state: dict, needs: dict[str, float], unlocks: RoomUnlocks, stickers: list[str] | None = None) -> None:
        self.character = dict(character)
        self.room_state = dict(room_state)
        self.needs = dict(needs)
        self.unlocks = unlocks
        if stickers is not None:
            self.sticker_tools = list(stickers)
        self.update()

    def show_bubble(self, text: str, duration: float = 3.2) -> None:
        self.speech_bubble = text
        self.speech_timer = duration
        self.update()

    def trigger_action(self, action: str) -> None:
        self.resume_animation()
        self.pending_action = action
        if action == "pc":
            self.target_x = self.DESK_X
            self.show_bubble("Инициализация ATX-OS...")
        elif action == "coffee":
            self.target_x = self.COFFEE_X
            self.show_bubble("Короткая пауза — горячий кофе.")
        elif action == "bed":
            self.target_x = self.BED_X
            self.show_bubble("Отдых восстановит энергию.")
        elif action == "stretch":
            self.target_x = self.char_x
            self.anim_state = "stretching"
            self.action_timer = 2.2
            self.pending_action = ""
            self.show_bubble("Лёгкая разминка — фокус возвращается.")
            self.action_completed.emit("stretch")
            return
        elif action == "snack":
            self.target_x = self.COFFEE_X
            self.show_bubble("Быстрый перекус...")
        elif action == "stand_up":
            self.char_x = self.DESK_X
            self.target_x = self.DESK_X - 0.07
            self.anim_state = "standing_up"
            self.action_timer = 0.65
            self.pending_action = ""
            self.monitor_booting = False
            self.monitor_power = 0.55
            self.show_bubble("Вышел из терминала.")
            return

        if abs(self.target_x - self.char_x) > 0.015:
            self.anim_state = "walking"
            self.facing = 1 if self.target_x >= self.char_x else -1
        else:
            self._begin_arrived_action()

    def _begin_arrived_action(self) -> None:
        act = self.pending_action
        self.pending_action = ""
        if act == "pc":
            self.facing = 1
            self.anim_state = "sitting_down"
            self.action_timer = 1.05
            self.monitor_booting = True
        elif act == "coffee":
            self.facing = -1
            self.anim_state = "drinking_coffee"
            self.action_timer = 2.2
            self.action_completed.emit("coffee")
        elif act == "snack":
            self.facing = -1
            self.anim_state = "drinking_coffee"
            self.action_timer = 1.5
            self.action_completed.emit("snack")
        elif act == "bed":
            self.facing = 1
            self.anim_state = "sleeping"
            self.action_timer = 2.6
            self.action_completed.emit("bed")
        else:
            self.anim_state = "idle"

    def _tick(self) -> None:
        now = time.monotonic()
        dt = min(0.1, max(0.001, now - self._last_tick))
        self._last_tick = now
        self._t += dt

        # Smooth parallax damping (disabled in low gfx mode)
        if self.gfx_mode == "low":
            self._px = 0.0
            self._py = 0.0
        else:
            damp = min(1.0, dt * 5.0)
            self._px += (self._px_target - self._px) * damp
            self._py += (self._py_target - self._py) * damp

        # Occasional distant lightning flash during rain in full/balanced modes
        if self.gfx_mode != "low" and self.room_state.get("weather", "rain") == "rain":
            if self._lightning_alpha > 0.0:
                self._lightning_alpha = max(0.0, self._lightning_alpha - dt * 2.2)
            elif random.random() < dt * 0.08:
                self._lightning_alpha = 0.42
        else:
            self._lightning_alpha = 0.0

        if self.speech_timer > 0:
            self.speech_timer -= dt
            if self.speech_timer <= 0:
                self.speech_bubble = ""

        for i, (rx, ry, spd) in enumerate(self._rain):
            ry += dt * spd * 1.15
            rx -= dt * 0.09
            if ry > 1.05 or rx < -0.05:
                rx = random.random() * 1.05
                ry = -0.04
            self._rain[i] = (rx, ry, spd)

        for i, (sx, sy) in enumerate(self._steam):
            sy += dt * 0.32
            if sy > 1.0:
                sy = 0.0
            self._steam[i] = (sx, sy)

        if self.monitor_booting:
            self.monitor_power = min(1.0, self.monitor_power + dt * 0.9)

        if self.anim_state == "walking":
            speed = 0.28
            diff = self.target_x - self.char_x
            step = speed * dt
            if abs(diff) <= step:
                self.char_x = self.target_x
                if self.pending_action:
                    self._begin_arrived_action()
                else:
                    self.anim_state = "idle"
            else:
                self.char_x += step if diff > 0 else -step
                self.facing = 1 if diff > 0 else -1
        elif self.action_timer > 0:
            self.action_timer -= dt
            if self.action_timer <= 0:
                if self.anim_state == "sitting_down":
                    self.anim_state = "typing"
                    self.monitor_power = 1.0
                    self.enter_pc_ready.emit()
                else:
                    self.anim_state = "idle"

        self.update()

    def _zones(self) -> dict[str, QRectF]:
        w, h = self.width(), self.height()
        floor_y = h * self.FLOOR_Y_RATIO
        return {
            "bed": QRectF(w * 0.04, floor_y - 90, w * 0.22, 95),
            "pc": QRectF(w * 0.36, floor_y - 165, w * 0.25, 170),
            "coffee": QRectF(w * 0.65, floor_y - 115, w * 0.14, 120),
        }

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        w = max(1.0, float(self.width()))
        h = max(1.0, float(self.height()))
        self._px_target = (pos.x() / w - 0.5) * 2.0
        self._py_target = (pos.y() / h - 0.5) * 2.0

        zone = ""
        for name, rect in self._zones().items():
            if rect.contains(pos):
                zone = name
                break
        self._hover_zone = zone
        self.setCursor(Qt.CursorShape.PointingHandCursor if zone else Qt.CursorShape.ArrowCursor)
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:
        self._px_target = 0.0
        self._py_target = 0.0
        self._hover_zone = ""
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position()
            for name, rect in self._zones().items():
                if rect.contains(pos):
                    self.trigger_action(name)
                    return
            self.pending_action = ""
            self.target_x = max(0.08, min(0.92, pos.x() / max(1, self.width())))
            self.anim_state = "walking"
            self.facing = 1 if self.target_x >= self.char_x else -1
        super().mousePressEvent(event)

    def paintEvent(self, _event) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        floor_y = h * self.FLOOR_Y_RATIO
        teal = QColor("#1ee3cf")
        cyan = QColor("#00d2ff")
        accent = QColor(self.character.get("accent_color", "#00f59b"))
        tod = str(self.room_state.get("time_of_day", "evening"))
        weather = str(self.room_state.get("weather", "rain"))
        sky_top, sky_bot, _wall_tint = SKY_PALETTES.get(tod, SKY_PALETTES["evening"])

        # Parallax offsets by depth layer
        far_x, far_y = -self._px * 10.0, -self._py * 4.0
        mid_x, mid_y = -self._px * 5.0, -self._py * 2.5
        fg_x = self._px * 3.0

        # --- Layer 0: Deep Noir Wall Backdrop ---
        wall_grad = QLinearGradient(0, 0, 0, floor_y)
        wall_grad.setColorAt(0.0, QColor("#070c15"))
        wall_grad.setColorAt(0.65, QColor("#0c1422"))
        wall_grad.setColorAt(1.0, QColor("#090f19"))
        p.fillRect(QRectF(0, 0, w, floor_y), wall_grad)

        # Subtle architectural panel lines
        p.setPen(QPen(QColor("#141f30"), 1))
        for i in range(1, 6):
            lx = w * (i / 6.0) + mid_x * 0.4
            p.drawLine(QPointF(lx, 0), QPointF(lx, floor_y))

        # --- Layer 1: Panoramic Noir Window with Parallax Skyline & Rain ---
        win_rect = QRectF(w * 0.25 + mid_x * 0.5, h * 0.08 + mid_y * 0.5, w * 0.50, h * 0.44)
        sky_grad = QLinearGradient(win_rect.left(), win_rect.top(), win_rect.left(), win_rect.bottom())
        if tod == "night":
            sky_grad.setColorAt(0.0, QColor("#04070e"))
            sky_grad.setColorAt(1.0, QColor("#0f2035"))
        elif tod == "evening":
            sky_grad.setColorAt(0.0, QColor("#0a1222"))
            sky_grad.setColorAt(0.65, QColor("#12263a"))
            sky_grad.setColorAt(1.0, QColor("#1e3d4c"))
        else:
            sky_grad.setColorAt(0.0, QColor(sky_bot).darker(140))
            sky_grad.setColorAt(1.0, QColor(sky_top).darker(120))
        p.fillRect(win_rect, sky_grad)

        p.save()
        p.setClipRect(win_rect)

        # Far skyline silhouette (slower parallax)
        far_towers = [(0.0, 0.50, 0.10), (0.10, 0.68, 0.09), (0.20, 0.44, 0.12), (0.34, 0.78, 0.11),
                      (0.47, 0.58, 0.10), (0.58, 0.82, 0.13), (0.72, 0.49, 0.11), (0.85, 0.71, 0.15)]
        for bx, bh, bw in far_towers:
            br = QRectF(
                win_rect.left() + bx * win_rect.width() + far_x,
                win_rect.bottom() - bh * win_rect.height() + far_y * 0.6,
                bw * win_rect.width(),
                bh * win_rect.height() + 10,
            )
            p.fillRect(br, QColor("#070d18"))

        # Mid skyline silhouette with crisp sparse city lights
        mid_towers = [(0.03, 0.36, 0.13), (0.18, 0.52, 0.11), (0.31, 0.32, 0.15), (0.49, 0.60, 0.12),
                      (0.64, 0.42, 0.13), (0.79, 0.55, 0.16)]
        for idx, (bx, bh, bw) in enumerate(mid_towers):
            br = QRectF(
                win_rect.left() + bx * win_rect.width() + mid_x,
                win_rect.bottom() - bh * win_rect.height() + mid_y * 0.5,
                bw * win_rect.width(),
                bh * win_rect.height() + 10,
            )
            p.fillRect(br, QColor("#040810"))
            p.setPen(QPen(QColor(22, 48, 66, 90), 1))
            p.drawLine(QPointF(br.left(), br.top()), QPointF(br.right(), br.top()))
            if tod in ("evening", "night"):
                p.setPen(Qt.PenStyle.NoPen)
                for wy in range(1, 7):
                    for wx in range(1, 4):
                        if ((wx * 11 + wy * 5 + idx * 7) % 4) == 0:
                            lc = QColor(teal if (wx + wy) % 3 else "#ffb800")
                            lc.setAlpha(120 if (wx + wy + int(self._t * 0.5)) % 5 else 185)
                            p.setBrush(lc)
                            p.drawRect(QRectF(br.left() + wx * 12, br.top() + wy * 15, 3, 2))

        # Subtle rain streaks on panoramic glass
        if weather == "rain" and self.gfx_mode != "low":
            p.setPen(QPen(QColor(120, 225, 240, 72), 1.0))
            for rx, ry, _ in self._rain:
                x = win_rect.left() + rx * win_rect.width()
                y = win_rect.top() + ry * win_rect.height()
                p.drawLine(QPointF(x, y), QPointF(x - 6, y + 16))

        # Distant soft lightning flash illuminating the skyline
        if self._lightning_alpha > 0.01:
            p.fillRect(win_rect, QColor(180, 230, 255, int(self._lightning_alpha * 140)))

        # Soft diagonal glass sheen
        sheen = QPainterPath()
        sheen.moveTo(win_rect.left() + 40, win_rect.top())
        sheen.lineTo(win_rect.left() + 90, win_rect.top())
        sheen.lineTo(win_rect.left() + 20, win_rect.bottom())
        sheen.lineTo(win_rect.left() - 30, win_rect.bottom())
        p.fillPath(sheen, QColor(120, 220, 255, 10))
        p.restore()

        # Minimalist mullion frame
        p.setPen(QPen(QColor("#1c293a"), 4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(win_rect)
        p.setPen(QPen(QColor("#15202f"), 2))
        p.drawLine(QPointF(win_rect.left() + win_rect.width() * 0.33, win_rect.top()), QPointF(win_rect.left() + win_rect.width() * 0.33, win_rect.bottom()))
        p.drawLine(QPointF(win_rect.left() + win_rect.width() * 0.67, win_rect.top()), QPointF(win_rect.left() + win_rect.width() * 0.67, win_rect.bottom()))

        # Subtle neon cornice strip (Level 2+)
        if self.unlocks.has_neon_strip:
            ng = QColor(teal)
            ng.setAlpha(45)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(ng)
            p.drawRect(QRectF(win_rect.left() - 10, win_rect.top() - 14, win_rect.width() + 20, 12))
            p.setBrush(accent)
            p.drawRect(QRectF(win_rect.left(), win_rect.top() - 10, win_rect.width(), 2.5))

        # --- Floor (reflective graphite noir) ---
        floor_grad = QLinearGradient(0, floor_y, 0, h)
        floor_grad.setColorAt(0.0, QColor("#0d1522"))
        floor_grad.setColorAt(1.0, QColor("#04070c"))
        p.fillRect(QRectF(0, floor_y, w, h - floor_y), floor_grad)
        p.setPen(QPen(QColor("#1d2d42"), 1.5))
        p.drawLine(QPointF(0, floor_y), QPointF(w, floor_y))

        # Volumetric cool glow cast from window onto floor
        win_floor = QLinearGradient(0, floor_y, 0, floor_y + 70)
        win_floor.setColorAt(0.0, QColor(30, 227, 207, 28))
        win_floor.setColorAt(1.0, QColor(30, 227, 207, 0))
        p.fillRect(QRectF(win_rect.left() - 20, floor_y, win_rect.width() + 40, 70), win_floor)

        # --- Bookshelf Silhouette (Level 2+) ---
        if self.unlocks.has_bookshelf:
            sh = QRectF(w * 0.05 + mid_x * 0.6, h * 0.20, w * 0.14, h * 0.30)
            p.setBrush(QColor("#090f18"))
            p.setPen(QPen(QColor("#1d2b3e"), 1.5))
            p.drawRect(sh)
            for row in range(3):
                ry = sh.top() + (row + 1) * (sh.height() / 3.2)
                p.drawLine(QPointF(sh.left(), ry), QPointF(sh.right(), ry))
                for bi in range(5):
                    bh = 18 + ((bi * 5 + row) % 9)
                    p.fillRect(QRectF(sh.left() + 8 + bi * 18, ry - bh, 11, bh), QColor("#121e2d"))
                    if (bi + row) % 3 == 0:
                        p.fillRect(QRectF(sh.left() + 8 + bi * 18, ry - bh, 11, 2), teal.darker(140))

        # --- Bed / Sofa (Left hotspot) ---
        bed_rect = QRectF(w * 0.04 + fg_x * 0.5, floor_y - 42, w * 0.20, 42)
        p.setPen(QPen(teal if self._hover_zone == "bed" else QColor("#1e2d40"), 1.8))
        p.setBrush(QColor("#0a111c"))
        p.drawRoundedRect(bed_rect, 4, 4)
        p.setBrush(QColor("#182636"))
        p.drawRoundedRect(QRectF(bed_rect.left() + 6, bed_rect.top() - 7, 34, 14), 5, 5)
        p.setBrush(QColor("#102030"))
        p.drawRoundedRect(QRectF(bed_rect.left() + 44, bed_rect.top() - 2, bed_rect.width() - 50, 30), 4, 4)

        # --- Wide Minimalist Desk & Monitors (Center hotspot) ---
        desk_x = w * 0.36 + fg_x
        desk_w = w * 0.25
        desk_y = floor_y - 60

        # Ambient radial glow from monitors illuminating the room & character
        glow_cx = desk_x + desk_w * 0.45
        glow_cy = desk_y - 26
        rad = QRadialGradient(glow_cx, glow_cy, desk_w * 0.95)
        g_col = QColor(PALETTE["red"] if self.alert_mode else (cyan if self.unlocks.monitors >= 2 else teal))
        g_col.setAlpha(int(35 + 62 * self.monitor_power))
        rad.setColorAt(0.0, g_col)
        rad.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(QRectF(glow_cx - desk_w, glow_cy - desk_w * 0.8, desk_w * 2, desk_w * 1.8), rad)

        # Desk frame (sleek legs + thin top slab)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#080d16"))
        p.drawRect(QRectF(desk_x + 12, desk_y + 8, 6, 52))
        p.drawRect(QRectF(desk_x + desk_w - 18, desk_y + 8, 6, 52))
        p.setPen(QPen(teal if self._hover_zone == "pc" else QColor("#25374d"), 1.8))
        p.setBrush(QColor("#0d1522"))
        p.drawRoundedRect(QRectF(desk_x, desk_y, desk_w, 9), 3, 3)

        # Ergonomic silhouette chair aligned directly with DESK_X
        chair_x = w * self.DESK_X + fg_x - 6
        p.setBrush(QColor("#080d16"))
        p.setPen(QPen(QColor("#1e2d40"), 1.4))
        p.drawRoundedRect(QRectF(chair_x - 19, floor_y - 68, 8, 42), 3, 3)
        p.drawRoundedRect(QRectF(chair_x - 19, floor_y - 30, 32, 7), 3, 3)

        # Monitors (1 -> 2 -> 3)
        num_mon = self.unlocks.monitors
        if num_mon == 1:
            mon_list = [(desk_x + desk_w * 0.34, 58, 36)]
        elif num_mon == 2:
            mon_list = [(desk_x + desk_w * 0.16, 54, 34), (desk_x + desk_w * 0.50, 58, 36)]
        else:
            mon_list = [
                (desk_x + desk_w * 0.06, 50, 32),
                (desk_x + desk_w * 0.33, 62, 38),
                (desk_x + desk_w * 0.65, 50, 32),
            ]

        for idx, (mx, mw, mh) in enumerate(mon_list):
            p.setBrush(QColor("#070c14"))
            p.setPen(QPen(QColor("#22344a"), 1.5))
            p.drawRect(QRectF(mx + mw / 2 - 2.5, desk_y - 8, 5, 8))
            p.drawRoundedRect(QRectF(mx, desk_y - mh - 8, mw, mh), 2, 2)

            scr_col = QColor(teal if idx == 0 else (accent if idx == 1 else cyan))
            scr_bg = QColor(scr_col)
            scr_bg.setAlpha(int(26 + 85 * self.monitor_power))
            p.fillRect(QRectF(mx + 2.5, desk_y - mh - 5.5, mw - 5, mh - 5), scr_bg)

            # Terminal lines animated subtly
            p.setPen(QPen(scr_col, 1.1))
            for li in range(5):
                ly = desk_y - mh - 1 + li * 6
                lw = (mw - 12) * (0.35 + 0.55 * abs(math.sin(self._t * 1.3 + li * 0.9 + idx)))
                p.drawLine(QPointF(mx + 6, ly), QPointF(mx + 6 + lw, ly))

        # Mechanical keyboard key-glow synced with typing state
        kb_rect = QRectF(desk_x + desk_w * 0.32, desk_y - 3, 36, 3.5)
        if self.unlocks.has_mech_keyboard or self.anim_state == "typing":
            pulse = 0.55 + 0.45 * abs(math.sin(self._t * (12.0 if self.anim_state == "typing" else 2.0)))
            kb_c = QColor(accent)
            kb_c.setAlpha(int(90 + 165 * pulse))
            p.fillRect(kb_rect, kb_c)
        else:
            p.fillRect(kb_rect, QColor("#1c2b3d"))

        # --- Coffee Station (Right hotspot) ---
        c_x = w * 0.67 + fg_x * 0.8
        c_w = w * 0.11
        c_y = floor_y - 52
        p.setPen(QPen(QColor(PALETTE["amber"]) if self._hover_zone == "coffee" else QColor("#1e2d40"), 1.6))
        p.setBrush(QColor("#0a111c"))
        p.drawRoundedRect(QRectF(c_x, c_y, c_w, 52), 3, 3)

        if self.unlocks.has_coffee_machine:
            p.setBrush(QColor("#111b29"))
            p.setPen(QPen(QColor("#26384f"), 1.2))
            p.drawRoundedRect(QRectF(c_x + 8, c_y - 36, 36, 36), 3, 3)
            led_a = int(120 + 120 * abs(math.sin(self._t * 2.2)))
            p.setBrush(QColor(30, 227, 207, led_a))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QRectF(c_x + 34, c_y - 29, 5, 5))

        mug_x = c_x + c_w - 25
        mug_y = c_y - 12
        p.setBrush(QColor("#142030"))
        p.setPen(QPen(QColor("#577596"), 1.1))
        p.drawRoundedRect(QRectF(mug_x, mug_y, 11, 12), 2, 2)

        # Delicate slow rising coffee steam wisps
        p.setPen(Qt.PenStyle.NoPen)
        for sx, sy in self._steam:
            a = int(90 * math.sin(math.pi * sy))
            p.setBrush(QColor(180, 235, 245, a))
            wx = mug_x + 3 + math.sin(self._t * 1.4 + sx * 6.28) * 5.0
            wy = mug_y - 4 - sy * 34.0
            sz = 2.5 + sy * 4.0
            p.drawEllipse(QRectF(wx, wy, sz, sz * 1.3))

        # --- Server Rack Silhouette with Pulsing LEDs (Level 3!) ---
        if self.unlocks.has_server_rack:
            sr = QRectF(w * 0.83 + fg_x * 0.5, floor_y - 168, w * 0.11, 168)
            p.fillRect(sr, QColor("#060b12"))
            p.setPen(QPen(QColor("#1d2f45"), 1.6))
            p.drawRect(sr)
            for row in range(9):
                ry = sr.top() + 12 + row * 16.5
                p.fillRect(QRectF(sr.left() + 7, ry, sr.width() - 14, 10), QColor("#0d1623"))
                pulse = 0.25 + 0.75 * abs(math.sin(self._t * (2.6 + (row % 3) * 0.9) + row))
                lc = QColor(teal if row % 2 == 0 else accent)
                lc.setAlpha(int(pulse * 255))
                p.setBrush(lc)
                p.setPen(Qt.PenStyle.NoPen)
                p.drawEllipse(QRectF(sr.left() + 12, ry + 3, 4, 4))
                ac = QColor(PALETTE["amber"] if (row % 4 == 1) else "#00d2ff")
                ac.setAlpha(int((1.0 - pulse * 0.6) * 180))
                p.setBrush(ac)
                p.drawEllipse(QRectF(sr.left() + 21, ry + 3, 3.5, 3.5))

        # --- Achievement Wall Stickers (unlocked tools appear on the noir wall) ---
        if self.sticker_tools:
            p.setFont(QFont("DejaVu Sans Mono", 7, QFont.Weight.Bold))
            for i, tid in enumerate(self.sticker_tools[:6]):
                sx = w * 0.77 + (i % 2) * 66 + mid_x * 0.5
                sy = h * 0.17 + (i // 2) * 32 + mid_y * 0.5
                srect = QRectF(sx, sy, 58, 22)
                p.setBrush(QColor("#111b2a"))
                p.setPen(QPen(teal if i % 2 == 0 else accent, 1.1))
                p.drawRoundedRect(srect, 3, 3)
                p.setPen(QColor("#d8f3f0"))
                p.drawText(srect, Qt.AlignmentFlag.AlignCenter, tid.upper()[:8])

        # --- Living Terminal Noir Pet (curled silhouette cat with tail sway & breathing) ---
        pet_x = w * 0.28 + fg_x * 0.7
        pet_y = floor_y - 2
        pet_breathe = math.sin(self._t * 1.8) * 1.1
        tail_wag = math.sin(self._t * (0.9 if tod == "night" else 2.1)) * 5.0
        p.setBrush(QColor("#0a1019"))
        p.setPen(QPen(teal.darker(150), 1.3))
        # Cat body
        p.drawEllipse(QRectF(pet_x - 16, pet_y - 14 - pet_breathe * 0.5, 32, 15 + pet_breathe * 0.5))
        # Cat head + ears
        p.drawEllipse(QRectF(pet_x + 8, pet_y - 21, 14, 13))
        ear1 = QPainterPath()
        ear1.moveTo(pet_x + 10, pet_y - 18)
        ear1.lineTo(pet_x + 12, pet_y - 26)
        ear1.lineTo(pet_x + 15, pet_y - 19)
        p.drawPath(ear1)
        ear2 = QPainterPath()
        ear2.moveTo(pet_x + 16, pet_y - 19)
        ear2.lineTo(pet_x + 19, pet_y - 26)
        ear2.lineTo(pet_x + 21, pet_y - 18)
        p.drawPath(ear2)
        # Subtle glowing eyes when awake (day/morning/evening)
        if tod != "night":
            p.setBrush(QColor("#1ee3cf"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawEllipse(QRectF(pet_x + 12, pet_y - 16, 2.2, 2.2))
            p.drawEllipse(QRectF(pet_x + 17, pet_y - 16, 2.2, 2.2))
        # Tail
        p.setPen(QPen(teal.darker(150), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        tpath = QPainterPath()
        tpath.moveTo(pet_x - 15, pet_y - 6)
        tpath.quadTo(pet_x - 28, pet_y - 12 + tail_wag, pet_x - 24, pet_y - 22 + tail_wag * 0.5)
        p.drawPath(tpath)

        # --- Character Semi-Silhouette with Monitor Rim Light ---
        tired = self.needs.get("energy", 80) < 35 or self.needs.get("focus", 80) < 35
        char_px = w * self.char_x + fg_x
        char_py = floor_y - 18 if self.anim_state == "sleeping" else floor_y
        dist_to_desk = abs(self.char_x - self.DESK_X)
        rim_strength = max(0.35, min(1.0, 1.0 - dist_to_desk * 1.4)) * (0.65 + 0.35 * self.monitor_power)
        draw_character(
            p,
            char_px,
            char_py,
            scale=1.22,
            character=self.character,
            state=self.anim_state,
            t=self._t,
            facing=self.facing,
            tired=tired,
            rim_color=QColor(PALETTE["red"]) if self.alert_mode else teal,
            rim_strength=rim_strength,
        )

        # --- Subtle Cinematic Vignette ---
        vig = QRadialGradient(w * 0.5, h * 0.45, max(w, h) * 0.72)
        vig.setColorAt(0.0, QColor(0, 0, 0, 0))
        vig.setColorAt(1.0, QColor(2, 5, 10, 130))
        p.fillRect(self.rect(), vig)

        # --- Hover label ---
        if self._hover_zone:
            labels = {
                "pc": "▸ ATX-OS // Сесть за терминал",
                "coffee": "▸ Кофе-станция // Пауза",
                "bed": "▸ Отдых // Восстановить силы",
            }
            zrect = self._zones()[self._hover_zone]
            p.setPen(teal)
            p.setFont(QFont("DejaVu Sans Mono", 10, QFont.Weight.Bold))
            p.drawText(
                QRectF(zrect.left() - 30, zrect.top() - 22, zrect.width() + 60, 18),
                Qt.AlignmentFlag.AlignCenter,
                labels[self._hover_zone],
            )

        # --- Minimalist Speech Bubble ---
        if self.speech_bubble:
            bx = max(16, min(w - 250, char_px - 115))
            by = char_py - 156
            brect = QRectF(bx, by, 232, 30)
            p.setBrush(QColor(8, 13, 22, 228))
            p.setPen(QPen(teal, 1.2))
            p.drawRoundedRect(brect, 6, 6)
            p.setPen(QColor("#d8f3f0"))
            p.setFont(QFont("DejaVu Sans Mono", 9))
            p.drawText(brect, Qt.AlignmentFlag.AlignCenter, self.speech_bubble)


class RoomView(QWidget):
    """Full Room / Workspace page with Terminal Noir scene, needs HUD and action dock."""

    enter_workspace_requested = Signal()
    action_triggered = Signal(str)
    edit_character_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        hud = QFrame()
        hud.setObjectName("panel")
        hl = QHBoxLayout(hud)
        hl.setContentsMargins(12, 8, 12, 8)
        hl.setSpacing(16)

        self.player_lbl = QLabel("Оператор: @operator")
        self.player_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-weight: bold;")
        hl.addWidget(self.player_lbl)

        self.time_lbl = QLabel("Вечер · Дождь")
        self.time_lbl.setObjectName("muted")
        hl.addWidget(self.time_lbl)

        self.unlock_lbl = QLabel("Уровень комнаты: 0")
        self.unlock_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 12px;")
        hl.addWidget(self.unlock_lbl)
        hl.addStretch()

        self.bars: dict[str, QProgressBar] = {}
        for key, title, col in (
            ("energy", "Энергия", PALETTE["green"]),
            ("focus", "Фокус", PALETTE["cyan"]),
            ("mood", "Настроение", PALETTE["amber"]),
            ("caffeine", "Кофеин", PALETTE["purple"]),
        ):
            box = QVBoxLayout()
            box.setSpacing(1)
            lbl = QLabel(title)
            lbl.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 10px;")
            bar = QProgressBar()
            bar.setFixedWidth(96)
            bar.setFixedHeight(12)
            bar.setStyleSheet(f"QProgressBar::chunk {{ background-color: {col}; }}")
            bar.setMaximum(100)
            box.addWidget(lbl)
            box.addWidget(bar)
            hl.addLayout(box)
            self.bars[key] = bar

        root.addWidget(hud)

        scene_frame = QFrame()
        scene_frame.setObjectName("panel")
        sf_l = QVBoxLayout(scene_frame)
        sf_l.setContentsMargins(3, 3, 3, 3)
        self.canvas = RoomCanvas()
        self.canvas.enter_pc_ready.connect(self.enter_workspace_requested.emit)
        self.canvas.action_completed.connect(self.action_triggered.emit)
        sf_l.addWidget(self.canvas)
        root.addWidget(scene_frame, 1)

        dock = QFrame()
        dock.setObjectName("panel")
        dl = QHBoxLayout(dock)
        dl.setContentsMargins(12, 8, 12, 8)
        dl.setSpacing(8)

        pc_btn = QPushButton("▸ Сесть за ПК (ATX-OS)")
        pc_btn.setObjectName("runBtn")
        pc_btn.clicked.connect(lambda: self.canvas.trigger_action("pc"))
        dl.addWidget(pc_btn)

        coffee_btn = QPushButton("Кофе / чай")
        coffee_btn.clicked.connect(lambda: self.canvas.trigger_action("coffee"))
        dl.addWidget(coffee_btn)

        snack_btn = QPushButton("Перекус")
        snack_btn.clicked.connect(lambda: self.canvas.trigger_action("snack"))
        dl.addWidget(snack_btn)

        stretch_btn = QPushButton("Разминка")
        stretch_btn.clicked.connect(lambda: self.canvas.trigger_action("stretch"))
        dl.addWidget(stretch_btn)

        bed_btn = QPushButton("Сон / отдых")
        bed_btn.clicked.connect(lambda: self.canvas.trigger_action("bed"))
        dl.addWidget(bed_btn)

        dl.addStretch()

        tod_btn = QPushButton("Время суток")
        tod_btn.clicked.connect(lambda: self.action_triggered.emit("cycle_time"))
        dl.addWidget(tod_btn)

        char_btn = QPushButton("Персонаж")
        char_btn.clicked.connect(self.edit_character_requested.emit)
        dl.addWidget(char_btn)

        root.addWidget(dock)

    def refresh(self, character: dict, room_state: dict, needs: dict[str, float], unlocks: RoomUnlocks, stickers: list[str] | None = None) -> None:
        self.player_lbl.setText(f"{character.get('name', 'Алекс')} (@{character.get('handle', 'operator')})")
        tod = TIME_LABELS.get(room_state.get("time_of_day", "evening"), "Вечер")
        wx = "Дождь" if room_state.get("weather", "rain") == "rain" else "Ясно"
        self.time_lbl.setText(f"{tod} · {wx} · CR: {room_state.get('credits', 0)}")
        self.unlock_lbl.setText(unlocks.summary)
        for key, bar in self.bars.items():
            bar.setValue(int(round(needs.get(key, 50))))
        self.canvas.set_data(character, room_state, needs, unlocks, stickers=stickers)

    def on_return_from_pc(self) -> None:
        self.canvas.resume_animation()
        self.canvas.trigger_action("stand_up")

    def pause(self) -> None:
        self.canvas.pause_animation()

    def resume(self) -> None:
        self.canvas.resume_animation()
