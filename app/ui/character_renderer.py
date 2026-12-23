"""Minimalist Sci-Fi / Terminal Noir 2D silhouette character renderer with rim light."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
)


def draw_character(
    painter: QPainter,
    cx: float,
    feet_y: float,
    scale: float,
    character: dict,
    state: str = "idle",
    t: float = 0.0,
    facing: int = 1,
    tired: bool = False,
    rim_color: QColor | None = None,
    rim_strength: float = 0.85,
) -> None:
    """Draw a high-contrast Terminal Noir semi-silhouette figure anchored at (cx, feet_y)."""
    painter.save()
    painter.translate(cx, feet_y)
    painter.scale(facing * scale, scale)

    accent = QColor(character.get("accent_color", "#00f59b"))
    rim = QColor(rim_color) if rim_color is not None else QColor("#26d9e8")
    rim_alpha = int(max(0.18, min(1.0, rim_strength)) * 225)
    rim.setAlpha(rim_alpha)

    outfit = character.get("outfit", "hoodie")
    hair = character.get("hair", "short")
    accessory = character.get("accessory", "headphones")

    # Noir graphite / deep slate silhouette tones
    sil_body = QColor("#0b1019")
    sil_mid = QColor("#111927")
    sil_head = QColor("#131c2b")
    rim_pen = QPen(rim, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    subtle_pen = QPen(QColor("#1e2b3e"), 1.0)

    # Sleeping horizontal pose
    if state == "sleeping":
        painter.translate(-8, -22)
        painter.rotate(-86)
        painter.translate(0, math.sin(t * 1.1) * 0.9)

    breathe = math.sin(t * 1.6) * 1.2 if state in ("idle", "typing", "drinking_coffee") else 0.0
    walk_phase = math.sin(t * 7.2) if state == "walking" else 0.0
    walk_bob = abs(math.cos(t * 7.2)) * -2.2 if state == "walking" else 0.0

    sit_drop = 0.0
    if state in ("sitting_down", "typing"):
        sit_drop = 15.0
    elif state == "standing_up":
        sit_drop = 7.0

    painter.translate(0, walk_bob + sit_drop)

    # Soft elliptical shadow + faint rim pool on floor
    if state != "sleeping":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 120))
        painter.drawEllipse(QRectF(-22, -4 - sit_drop * 0.25, 44, 9))
        pool = QColor(rim)
        pool.setAlpha(int(26 * rim_strength))
        painter.setBrush(pool)
        painter.drawEllipse(QRectF(-10, -3 - sit_drop * 0.25, 36, 7))

    # --- Legs (clean geometric silhouette) ---
    painter.setBrush(sil_body)
    painter.setPen(subtle_pen)
    if state in ("sitting_down", "typing"):
        painter.drawRoundedRect(QRectF(-11, -33, 27, 11), 5, 5)
        painter.drawRoundedRect(QRectF(7, -27, 10, 26), 4, 4)
        # Rim light along knee/shin facing monitor
        painter.setPen(rim_pen)
        painter.drawLine(QPointF(16, -24), QPointF(16, -3))
        painter.drawLine(QPointF(4, -33), QPointF(15, -32))
    else:
        leg_l = walk_phase * 7.0
        leg_r = -walk_phase * 7.0
        for lx, ang, has_rim in ((-6, leg_l * 2.0, False), (6, leg_r * 2.0, True)):
            painter.save()
            painter.translate(lx, -34)
            painter.rotate(ang)
            painter.setBrush(sil_body)
            painter.setPen(subtle_pen)
            painter.drawRoundedRect(QRectF(-4.5, 0, 9, 34), 4, 4)
            if has_rim:
                painter.setPen(rim_pen)
                painter.drawLine(QPointF(4.2, 2), QPointF(4.2, 31))
            painter.restore()

    # --- Torso (stylized outfit silhouette) ---
    torso_top = -74 + breathe
    torso_path = QPainterPath()
    if outfit == "techwear":
        torso_path.moveTo(-16, torso_top + 4)
        torso_path.lineTo(-10, torso_top - 2)
        torso_path.lineTo(10, torso_top - 2)
        torso_path.lineTo(17, torso_top + 6)
        torso_path.lineTo(14, torso_top + 42)
        torso_path.lineTo(-15, torso_top + 42)
        torso_path.closeSubpath()
    elif outfit == "jacket":
        torso_path.addRoundedRect(QRectF(-17, torso_top, 34, 41), 9, 9)
    elif outfit == "sweater":
        torso_path.addRoundedRect(QRectF(-14, torso_top, 28, 42), 7, 7)
    else:  # hoodie
        torso_path.moveTo(-15, torso_top + 6)
        torso_path.cubicTo(-15, torso_top - 5, 14, torso_top - 5, 15, torso_top + 6)
        torso_path.lineTo(16, torso_top + 42)
        torso_path.lineTo(-15, torso_top + 42)
        torso_path.closeSubpath()

    t_grad = QLinearGradient(-16, torso_top, 16, torso_top)
    t_grad.setColorAt(0.0, sil_body)
    t_grad.setColorAt(0.75, sil_mid)
    t_grad.setColorAt(1.0, QColor("#182a3d"))
    painter.setBrush(t_grad)
    painter.setPen(subtle_pen)
    painter.drawPath(torso_path)

    # Subtle glowing chest/collar seam
    seam = QColor(accent)
    seam.setAlpha(155)
    painter.setPen(QPen(seam, 1.5))
    if outfit == "hoodie":
        painter.drawLine(QPointF(2, torso_top + 5), QPointF(2, torso_top + 28))
    elif outfit == "techwear":
        painter.drawLine(QPointF(-10, torso_top + 14), QPointF(14, torso_top + 14))
    elif outfit == "jacket":
        painter.drawLine(QPointF(9, torso_top + 6), QPointF(9, torso_top + 36))
    else:
        painter.drawLine(QPointF(-11, torso_top + 18), QPointF(11, torso_top + 18))

    # Crisp rim light on front torso edge
    painter.setPen(rim_pen)
    painter.drawLine(QPointF(13, torso_top + 4), QPointF(14, torso_top + 39))

    # --- Arms ---
    if state == "stretching":
        stretch = math.sin(t * 3.0) * 5.0
        for sx, ang, front in ((-14, -148 + stretch, False), (14, 148 - stretch, True)):
            painter.save()
            painter.translate(sx, torso_top + 7)
            painter.rotate(ang)
            painter.setBrush(sil_mid)
            painter.setPen(rim_pen if front else subtle_pen)
            painter.drawRoundedRect(QRectF(-3.8, 0, 7.6, 28), 3.8, 3.8)
            painter.restore()
    elif state == "typing":
        tap_l = math.sin(t * 14.0) * 2.4
        tap_r = math.cos(t * 14.0) * 2.4
        painter.setBrush(sil_mid)
        painter.setPen(subtle_pen)
        painter.drawRoundedRect(QRectF(4, torso_top + 12, 23, 7.5), 3.5, 3.5)
        painter.setPen(rim_pen)
        painter.drawLine(QPointF(8, torso_top + 12), QPointF(26, torso_top + 12))
        painter.setBrush(rim)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QRectF(23, torso_top + 12 + tap_l, 5.5, 4.5))
        painter.drawEllipse(QRectF(27, torso_top + 14 + tap_r, 5.0, 4.0))
    elif state == "drinking_coffee":
        sip = math.sin(t * 3.2) * 2.0
        painter.setBrush(sil_mid)
        painter.setPen(rim_pen)
        painter.drawRoundedRect(QRectF(7, torso_top + 2 + sip, 16, 7.5), 3.5, 3.5)
        # Minimalist glowing mug silhouette
        painter.setBrush(QColor("#1c2a3a"))
        painter.setPen(QPen(rim, 1.4))
        painter.drawRoundedRect(QRectF(14, torso_top - 11 + sip, 9, 12), 2, 2)
    else:
        swing = walk_phase * 20.0
        for sx, ang, front in ((-14, swing, False), (14, -swing, True)):
            painter.save()
            painter.translate(sx, torso_top + 7)
            painter.rotate(ang)
            painter.setBrush(sil_body if not front else sil_mid)
            painter.setPen(subtle_pen)
            painter.drawRoundedRect(QRectF(-3.8, 0, 7.6, 28), 3.8, 3.8)
            if front:
                painter.setPen(rim_pen)
                painter.drawLine(QPointF(3.5, 2), QPointF(3.5, 26))
            painter.restore()

    # --- Head (semi-silhouette with sharp rim arc) ---
    head_y = -100 + breathe
    painter.setBrush(sil_head)
    painter.setPen(subtle_pen)
    painter.drawRect(QRectF(-4, head_y + 21, 8, 7))
    painter.drawEllipse(QRectF(-13.5, head_y, 27, 26))

    # Crisp rim light curve along face/forehead facing the screen
    painter.setPen(QPen(rim, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawArc(QRectF(-13.5, head_y, 27, 26), -45 * 16, 115 * 16)

    # Subtle glowing eye slit (blinks calmly; slower/dimmer if tired)
    blink_period = 3.0 if tired else 4.6
    blink = (t % blink_period) > (blink_period - 0.14)
    if state != "sleeping" and not blink and accessory != "visor":
        eye_c = QColor(rim)
        eye_c.setAlpha(150 if tired else 220)
        painter.setBrush(eye_c)
        painter.setPen(Qt.PenStyle.NoPen)
        eye_h = 2.0 if tired else 2.8
        painter.drawRoundedRect(QRectF(4.0, head_y + 11.5, 5.2, eye_h), 1.2, 1.2)

    # --- Minimalist Hairstyle Silhouette ---
    painter.setBrush(QColor("#080c14"))
    painter.setPen(Qt.PenStyle.NoPen)
    if hair == "spiky":
        hp = QPainterPath()
        hp.moveTo(-14, head_y + 9)
        hp.lineTo(-13, head_y - 4)
        hp.lineTo(-5, head_y + 1)
        hp.lineTo(1, head_y - 9)
        hp.lineTo(7, head_y + 1)
        hp.lineTo(13, head_y - 4)
        hp.lineTo(13, head_y + 8)
        hp.closeSubpath()
        painter.drawPath(hp)
    elif hair == "long":
        painter.drawRoundedRect(QRectF(-15, head_y + 1, 29, 9), 4, 4)
        painter.drawRoundedRect(QRectF(-16, head_y + 7, 7, 22), 3, 3)
    elif hair == "beanie":
        painter.drawChord(QRectF(-14, head_y - 7, 28, 25), 0, 180 * 16)
        painter.setBrush(accent.darker(155))
        painter.drawRoundedRect(QRectF(-15, head_y + 3, 29, 5), 2, 2)
    else:  # short
        hp = QPainterPath()
        hp.moveTo(-14, head_y + 10)
        hp.cubicTo(-14, head_y - 6, 13, head_y - 6, 13, head_y + 8)
        hp.cubicTo(6, head_y + 4, -6, head_y + 4, -14, head_y + 10)
        painter.drawPath(hp)

    # --- Accessories (noir glowing line accents) ---
    if accessory == "headphones":
        painter.setPen(QPen(accent, 2.2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(-15, head_y - 4, 30, 26), 0, 180 * 16)
        painter.setBrush(QColor("#0a0f18"))
        painter.setPen(QPen(accent, 1.4))
        painter.drawRoundedRect(QRectF(-16, head_y + 9, 5.5, 10), 2.5, 2.5)
        painter.drawRoundedRect(QRectF(10, head_y + 9, 5.5, 10), 2.5, 2.5)
    elif accessory == "glasses":
        painter.setPen(QPen(accent, 1.4))
        painter.setBrush(QColor(0, 210, 255, 38))
        painter.drawRoundedRect(QRectF(1.5, head_y + 9.5, 9, 6), 1.5, 1.5)
    elif accessory == "visor":
        vc = QColor(accent)
        vc.setAlpha(205)
        painter.setBrush(vc)
        painter.setPen(QPen(QColor("#e6ffff"), 0.8))
        painter.drawRoundedRect(QRectF(-1.5, head_y + 9.5, 14.5, 5.2), 2.5, 2.5)

    painter.restore()

    # Minimalist glowing Zzz when sleeping
    if state == "sleeping":
        painter.save()
        painter.setPen(QPen(rim, 1.0))
        painter.setFont(QFont("DejaVu Sans Mono", 10, QFont.Weight.Bold))
        z_off = (t * 10.0) % 22.0
        painter.drawText(QPointF(cx + 12, feet_y - 36 - z_off), "z")
        painter.drawText(QPointF(cx + 22, feet_y - 48 - z_off * 0.7), "Z")
        painter.restore()
