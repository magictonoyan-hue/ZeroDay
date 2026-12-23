"""Smooth HD 2D (1280x720) Terminal Noir room & character graphics (VA-11 Hall-A / Hacknet feel)."""
from __future__ import annotations

import math
import pygame

from game.theme import VIRTUAL_H, VIRTUAL_W


def _draw_vgrad(surf: pygame.Surface, rect: pygame.Rect, top: tuple[int, int, int], bot: tuple[int, int, int]) -> None:
    h = max(1, rect.h)
    for y in range(h):
        k = y / h
        c = (
            int(top[0] + (bot[0] - top[0]) * k),
            int(top[1] + (bot[1] - top[1]) * k),
            int(top[2] + (bot[2] - top[2]) * k),
        )
        pygame.draw.line(surf, c, (rect.x, rect.y + y), (rect.right - 1, rect.y + y))


def _draw_soft_glow(surf: pygame.Surface, cx: int, cy: int, rx: int, ry: int, color: tuple[int, int, int], peak_alpha: int) -> None:
    glow = pygame.Surface((rx * 2, ry * 2), pygame.SRCALPHA)
    steps = 12
    for i in range(steps, 0, -1):
        k = i / steps
        a = int(peak_alpha * (1.0 - k) ** 1.6)
        if a <= 0:
            continue
        pygame.draw.ellipse(
            glow, (*color, a),
            (int(rx * (1 - k)), int(ry * (1 - k)), int(rx * 2 * k), int(ry * 2 * k)),
        )
    surf.blit(glow, (cx - rx, cy - ry))


def draw_pixel_room(
    surf: pygame.Surface,
    t: float,
    rain_drops: list[list[float]],
    steam: list[list[float]],
    monitors: int = 3,
    stickers: list[str] | None = None,
    tod: str = "evening",
    hover_zone: str = "",
    lightning: float = 0.0,
) -> None:
    """Draw a smooth, atmospheric HD 1280x720 Terminal Noir room."""
    floor_y = 540
    teal = (30, 227, 207)
    cyan = (0, 210, 255)
    green = (0, 245, 155)
    amber = (255, 184, 0)

    # 1. Smooth Wall & Floor Gradients
    _draw_vgrad(surf, pygame.Rect(0, 0, VIRTUAL_W, floor_y), (7, 11, 19), (14, 22, 35))
    _draw_vgrad(surf, pygame.Rect(0, floor_y, VIRTUAL_W, VIRTUAL_H - floor_y), (12, 20, 32), (5, 8, 13))

    # Subtle architectural wall seams + trim
    for px in (200, 420, 860, 1080):
        pygame.draw.line(surf, (19, 30, 46), (px, 0), (px, floor_y), 1)
    pygame.draw.rect(surf, (18, 28, 42), (0, floor_y - 12, VIRTUAL_W, 12))
    pygame.draw.line(surf, (42, 62, 86), (0, floor_y - 12), (VIRTUAL_W, floor_y - 12), 1)

    # 2. Panoramic Noir Window
    win = pygame.Rect(310, 56, 660, 336)
    pygame.draw.rect(surf, (18, 28, 42), win.inflate(14, 14), border_radius=4)
    pygame.draw.rect(surf, (44, 66, 92), win.inflate(14, 14), 1, border_radius=4)
    sky_top = (6, 12, 24) if tod != "morning" else (24, 38, 60)
    sky_bot = (18, 36, 56) if tod != "morning" else (58, 86, 116)
    _draw_vgrad(surf, win, sky_top, sky_bot)

    # Distant lightning flash
    if lightning > 0.02:
        ls = pygame.Surface((win.w, win.h), pygame.SRCALPHA)
        ls.fill((180, 230, 255, int(lightning * 95)))
        surf.blit(ls, win.topleft)

    # Layered smooth skyline silhouettes + warm/teal city windows
    towers = [
        (318, 224, 70, (6, 11, 20)), (392, 162, 64, (8, 14, 26)), (460, 248, 86, (5, 10, 18)),
        (552, 134, 78, (8, 15, 28)), (640, 198, 68, (6, 12, 22)), (714, 116, 88, (7, 13, 25)),
        (808, 218, 72, (6, 11, 20)), (884, 168, 78, (5, 10, 19)),
    ]
    for tx, ty, tw, tc in towers:
        th = win.bottom - ty
        pygame.draw.rect(surf, tc, (tx, ty, tw, th))
        pygame.draw.line(surf, (28, 52, 74), (tx, ty), (tx + tw - 1, ty), 1)
        for gy in range(ty + 14, win.bottom - 10, 16):
            for gx in range(tx + 9, tx + tw - 10, 13):
                if ((gx * 7 + gy * 13) % 5) == 0:
                    wcol = teal if ((gx + gy) % 3) else amber
                    if ((gx + int(t * 0.4)) % 7) != 0:
                        pygame.draw.rect(surf, wcol, (gx, gy, 5, 3))

    # Diagonal sleek rain streaks clipped to window
    prev_clip = surf.get_clip()
    surf.set_clip(win)
    for drop in rain_drops:
        dx, dy = drop[0], drop[1]
        pygame.draw.aaline(surf, (125, 222, 242), (dx, dy), (dx - 7, dy + 22))
    # Subtle glass sheen
    sheen = pygame.Surface((win.w, win.h), pygame.SRCALPHA)
    pygame.draw.polygon(sheen, (140, 220, 255, 14), [(60, 0), (120, 0), (32, win.h), (-28, win.h)])
    surf.blit(sheen, win.topleft)
    surf.set_clip(prev_clip)

    # Window mullions & soft glowing neon cornice
    pygame.draw.rect(surf, (22, 34, 48), (win.x + 218, win.y, 6, win.h))
    pygame.draw.rect(surf, (22, 34, 48), (win.x + 436, win.y, 6, win.h))
    _draw_soft_glow(surf, win.centerx, win.y - 14, 340, 22, green, 38)
    pygame.draw.rect(surf, green, (win.x, win.y - 16, win.w, 3), border_radius=2)

    # Window reflection pool on floor
    _draw_soft_glow(surf, win.centerx, floor_y + 24, 340, 48, cyan, 26)

    # 3. Sleek Bookshelf (Left wall)
    sh = pygame.Rect(46, 178, 184, 232)
    pygame.draw.rect(surf, (11, 17, 26), sh, border_radius=6)
    pygame.draw.rect(surf, (38, 56, 78), sh, 1, border_radius=6)
    bcols = [cyan, green, amber, (255, 51, 102), (168, 85, 247)]
    for row in range(3):
        ry = sh.y + 68 + row * 70
        pygame.draw.rect(surf, (26, 38, 54), (sh.x + 6, ry, sh.w - 12, 4))
        for bi in range(7):
            bh = 30 + ((bi * 9 + row * 7) % 20)
            bx = sh.x + 12 + bi * 23
            pygame.draw.rect(surf, (18, 29, 43), (bx, ry - bh, 17, bh), border_radius=2)
            if (bi + row) % 2 == 0:
                pygame.draw.rect(surf, bcols[(bi + row) % len(bcols)], (bx, ry - bh + 3, 17, 3), border_radius=1)

    # 4. Wall Achievement Stickers (Right wall)
    st_list = stickers or ["NMAP", "SQL", "PCAP", "TLS"]
    st_box = pygame.Rect(1018, 126, 212, 124)
    pygame.draw.rect(surf, (11, 17, 26), st_box, border_radius=6)
    pygame.draw.rect(surf, amber if hover_zone == "stickers" else (38, 56, 78), st_box, 1, border_radius=6)
    for idx, label in enumerate(st_list[:4]):
        sx = st_box.x + 14 + (idx % 2) * 96
        sy = st_box.y + 18 + (idx // 2) * 48
        col = green if idx % 2 == 0 else cyan
        pygame.draw.rect(surf, (17, 28, 42), (sx, sy, 86, 36), border_radius=4)
        pygame.draw.rect(surf, col, (sx, sy, 86, 36), 1, border_radius=4)
        pygame.draw.rect(surf, col, (sx + 10, sy + 16, 54, 3), border_radius=1)

    # 5. Cozy Bed / Sofa (Left hotspot)
    bed = pygame.Rect(42, floor_y - 54, 240, 56)
    pygame.draw.rect(surf, (13, 20, 31), bed, border_radius=8)
    pygame.draw.rect(surf, teal if hover_zone == "bed" else (40, 60, 84), bed, 2 if hover_zone == "bed" else 1, border_radius=8)
    pygame.draw.rect(surf, (18, 28, 44), (bed.x - 4, bed.y - 34, 14, 92), border_radius=5)
    pygame.draw.rect(surf, (195, 214, 228), (bed.x + 22, bed.y - 12, 52, 22), border_radius=8)
    pygame.draw.rect(surf, (16, 48, 58), (bed.x + 76, bed.y - 4, 152, 46), border_radius=7)
    pygame.draw.rect(surf, (24, 72, 82), (bed.x + 76, bed.y - 4, 152, 8), border_radius=4)

    # 6. Wide Desk + Soft Neon Glow + Monitors (Center PC hotspot)
    desk = pygame.Rect(430, floor_y - 76, 376, 14)
    _draw_soft_glow(surf, desk.centerx, desk.y - 52, 230, 118, cyan if hover_zone != "pc" else green, 52)
    pygame.draw.rect(surf, (10, 15, 24), (desk.x + 18, desk.bottom, 10, 66), border_radius=2)
    pygame.draw.rect(surf, (10, 15, 24), (desk.right - 28, desk.bottom, 10, 66), border_radius=2)
    pygame.draw.rect(surf, (20, 30, 46), desk, border_radius=4)
    pygame.draw.rect(surf, green if hover_zone == "pc" else (46, 70, 98), desk, 2 if hover_zone == "pc" else 1, border_radius=4)

    mon_xs = [desk.x + 28, desk.x + 132, desk.x + 258] if monitors >= 3 else ([desk.x + 72, desk.x + 206] if monitors == 2 else [desk.x + 134])
    for i, mx in enumerate(mon_xs):
        mw = 108 if i == 1 else 90
        mh = 68 if i == 1 else 58
        my = desk.y - mh - 14
        pygame.draw.rect(surf, (26, 38, 56), (mx + mw // 2 - 4, desk.y - 14, 8, 14), border_radius=2)
        pygame.draw.rect(surf, (8, 12, 18), (mx, my, mw, mh), border_radius=5)
        scr_c = green if i == 1 else (cyan if i == 0 else teal)
        pygame.draw.rect(surf, (scr_c[0] // 6, scr_c[1] // 6, scr_c[2] // 6), (mx + 4, my + 4, mw - 8, mh - 8), border_radius=3)
        pygame.draw.rect(surf, (44, 68, 92), (mx, my, mw, mh), 1, border_radius=5)
        for li in range(5):
            lw = 22 + int((mw - 38) * (0.35 + 0.55 * abs(math.sin(t * 1.9 + li + i))))
            pygame.draw.rect(surf, scr_c, (mx + 10, my + 12 + li * 10, lw, 3), border_radius=1)

    # Glowing Mechanical Keyboard
    pulse = 140 + int(110 * abs(math.sin(t * 4.0)))
    pygame.draw.rect(surf, (0, min(255, pulse), 165), (desk.x + 148, desk.y - 6, 78, 5), border_radius=2)

    # Ergonomic Chair
    cx = 524
    pygame.draw.rect(surf, (11, 17, 26), (cx - 22, floor_y - 84, 12, 56), border_radius=5)
    pygame.draw.rect(surf, (18, 28, 42), (cx - 22, floor_y - 36, 48, 11), border_radius=4)
    pygame.draw.rect(surf, (24, 38, 56), (cx - 4, floor_y - 25, 8, 25))

    # 7. Coffee Station & Delicate Steam (Right hotspot)
    ctab = pygame.Rect(862, floor_y - 64, 134, 66)
    pygame.draw.rect(surf, (13, 20, 31), ctab, border_radius=6)
    pygame.draw.rect(surf, amber if hover_zone == "coffee" else (40, 60, 84), ctab, 2 if hover_zone == "coffee" else 1, border_radius=6)
    pygame.draw.rect(surf, (26, 38, 54), (ctab.x + 12, ctab.y - 48, 52, 48), border_radius=5)
    pygame.draw.rect(surf, (48, 66, 90), (ctab.x + 12, ctab.y - 48, 52, 48), 1, border_radius=5)
    pygame.draw.circle(surf, green if int(t * 2) % 2 == 0 else amber, (ctab.x + 50, ctab.y - 36), 4)
    # Mug & smooth rising steam
    mx, my = ctab.x + 88, ctab.y - 20
    pygame.draw.rect(surf, (218, 230, 240), (mx, my, 18, 20), border_radius=3)
    pygame.draw.arc(surf, (218, 230, 240), (mx + 14, my + 4, 9, 12), -1.5, 1.5, 2)
    for st in steam:
        sy = int(my - 6 - st[1] * 40)
        sx = int(mx + 8 + math.sin(t * 2.0 + st[0] * 6) * 6)
        a = max(0, min(140, int(125 * math.sin(math.pi * st[1]))))
        sp = pygame.Surface((12, 12), pygame.SRCALPHA)
        pygame.draw.circle(sp, (215, 238, 248, a), (6, 6), int(3 + st[1] * 3))
        surf.blit(sp, (sx - 6, sy - 6))

    # 8. Server Rack with Pulsing LEDs
    sr = pygame.Rect(1056, floor_y - 242, 162, 244)
    pygame.draw.rect(surf, (8, 13, 21), sr, border_radius=6)
    pygame.draw.rect(surf, (36, 56, 80), sr, 1, border_radius=6)
    for row in range(9):
        ry = sr.y + 14 + row * 25
        pygame.draw.rect(surf, (15, 24, 38), (sr.x + 10, ry, sr.w - 20, 18), border_radius=3)
        on = ((int(t * 4) + row * 3) % 4) != 0
        pygame.draw.circle(surf, green if on else (20, 44, 44), (sr.x + 22, ry + 9), 3)
        pygame.draw.circle(surf, amber if ((int(t * 2) + row) % 5 == 0) else cyan, (sr.x + 36, ry + 9), 3)

    # 9. Smooth Silhouette Cat near desk
    cat_x, cat_y = 352, floor_y - 4
    cb = math.sin(t * 1.9) * 1.6
    pygame.draw.ellipse(surf, (11, 18, 28), (cat_x - 20, cat_y - 16 - int(cb), 40, 18 + int(cb)))
    pygame.draw.ellipse(surf, (30, 227, 207), (cat_x - 20, cat_y - 16 - int(cb), 40, 18 + int(cb)), 1)
    pygame.draw.circle(surf, (14, 22, 34), (cat_x + 18, cat_y - 20), 10)
    pygame.draw.polygon(surf, (14, 22, 34), [(cat_x + 10, cat_y - 24), (cat_x + 13, cat_y - 34), (cat_x + 18, cat_y - 27)])
    pygame.draw.polygon(surf, (14, 22, 34), [(cat_x + 18, cat_y - 27), (cat_x + 23, cat_y - 34), (cat_x + 26, cat_y - 24)])
    pygame.draw.circle(surf, green, (cat_x + 15, cat_y - 21), 2)
    pygame.draw.circle(surf, green, (cat_x + 22, cat_y - 21), 2)
    tw = math.sin(t * 2.2) * 5
    pygame.draw.line(surf, (30, 90, 102), (cat_x - 18, cat_y - 8), (cat_x - 36, cat_y - 18 + int(tw)), 4)


def draw_pixel_character(
    surf: pygame.Surface,
    cx: float,
    feet_y: float,
    state: str = "idle",
    t: float = 0.0,
    facing: int = 1,
) -> None:
    """Draw a smooth HD 2D Terminal Noir silhouette operator with glowing rim light."""
    x = int(cx)
    y = int(feet_y)
    breathe = math.sin(t * 2.2) * 1.8 if state in ("idle", "typing") else 0.0
    walk = math.sin(t * 8.5) * 7.0 if state == "walking" else 0.0
    sit = 14 if state == "typing" else 0

    rim = (30, 227, 207)
    accent = (0, 245, 155)
    body = (18, 28, 42)
    dark = (9, 15, 24)
    skin = (232, 188, 152)

    # Soft ground shadow
    sh = pygame.Surface((60, 16), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 120), (0, 0, 60, 16))
    surf.blit(sh, (x - 30, y - 7))

    # Legs
    if state == "typing":
        pygame.draw.rect(surf, dark, (x - 10, y - 30 + sit, 28, 12), border_radius=5)
        pygame.draw.rect(surf, dark, (x + 12, y - 22 + sit, 11, 22 - sit + 8), border_radius=4)
    else:
        pygame.draw.rect(surf, dark, (x - 13, y - 34 + max(0, int(walk)), 10, 34 - max(0, int(walk))), border_radius=4)
        pygame.draw.rect(surf, dark, (x + 3, y - 34 + max(0, int(-walk)), 10, 34 - max(0, int(-walk))), border_radius=4)

    # Torso (rounded hoodie + rim light facing monitor)
    ty = int(y - 76 + breathe + sit)
    pygame.draw.rect(surf, body, (x - 18, ty, 36, 44), border_radius=10)
    pygame.draw.rect(surf, (26, 40, 58), (x - 14, ty + 4, 28, 36), border_radius=8)
    pygame.draw.rect(surf, accent, (x - 1, ty + 8, 3, 28), border_radius=1)
    rim_x = x + 17 if facing >= 0 else x - 18
    pygame.draw.line(surf, rim, (rim_x, ty + 4), (rim_x, ty + 40), 2)

    # Arms
    if state == "typing":
        tap = int(math.sin(t * 15.0) * 2)
        pygame.draw.rect(surf, body, (x + 12, ty + 14 + tap, 26, 10), border_radius=5)
        pygame.draw.circle(surf, rim, (x + 38, ty + 19 + tap), 4)
    elif state == "drinking_coffee":
        pygame.draw.rect(surf, body, (x + 10, ty + 4, 16, 10), border_radius=4)
        pygame.draw.rect(surf, (220, 232, 240), (x + 18, ty - 14, 11, 14), border_radius=2)
    else:
        pygame.draw.rect(surf, dark, (x - 24, ty + 6 + int(walk * 0.4), 7, 28), border_radius=3)
        pygame.draw.rect(surf, body, (x + 17, ty + 6 - int(walk * 0.4), 7, 28), border_radius=3)

    # Head + smooth headphones + eyes
    hy = ty - 34
    pygame.draw.circle(surf, skin, (x, hy + 16), 15)
    pygame.draw.arc(surf, (28, 36, 52), (x - 16, hy, 32, 28), 0, math.pi, 7)
    pygame.draw.rect(surf, (28, 36, 52), (x - 15, hy + 1, 30, 9), border_radius=4)
    # Headphones
    pygame.draw.arc(surf, accent, (x - 18, hy - 2, 36, 30), 0, math.pi, 3)
    pygame.draw.rect(surf, accent, (x - 20, hy + 11, 5, 13), border_radius=2)
    pygame.draw.rect(surf, accent, (x + 15, hy + 11, 5, 13), border_radius=2)
    # Eyes (blink occasionally)
    blink = (t % 4.0) > 3.84
    if not blink:
        ex = x + 2 if facing >= 0 else x - 10
        pygame.draw.circle(surf, (12, 18, 28), (ex, hy + 17), 2)
        pygame.draw.circle(surf, rim, (ex + 7, hy + 17), 2)
