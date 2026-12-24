"""High-craft Terminal Noir native HD rendering primitives (glow, glass, bevels, vector icons)."""
from __future__ import annotations

import math
import pygame

from game.theme import PALETTE, VIRTUAL_H, VIRTUAL_W, get_font


def _lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def draw_glow_rect(
    surf: pygame.Surface,
    rect: pygame.Rect,
    color: tuple[int, int, int],
    radius: int = 8,
    layers: int = 4,
    spread: int = 3,
    max_alpha: int = 44,
) -> None:
    """Soft layered neon halo around a rounded rectangle (zero external blur deps)."""
    pad = layers * spread + 2
    g = pygame.Surface((rect.w + pad * 2, rect.h + pad * 2), pygame.SRCALPHA)
    for i in range(layers, 0, -1):
        exp = i * spread
        alpha = int(max_alpha * ((layers - i + 1) / (layers + 1)) ** 1.35)
        gr = pygame.Rect(pad - exp, pad - exp, rect.w + exp * 2, rect.h + exp * 2)
        pygame.draw.rect(g, (*color, alpha), gr, width=0, border_radius=radius + exp // 2)
    surf.blit(g, (rect.x - pad, rect.y - pad))


def draw_corner_ticks(
    surf: pygame.Surface,
    rect: pygame.Rect,
    color: tuple[int, int, int],
    length: int = 8,
    thickness: int = 2,
    pad: int = 0,
) -> None:
    """Crisp L-shaped Terminal Noir corner brackets."""
    l = rect.left - pad
    r = rect.right + pad - 1
    t = rect.top - pad
    b = rect.bottom + pad - 1
    # Top-left
    pygame.draw.line(surf, color, (l, t), (l + length, t), thickness)
    pygame.draw.line(surf, color, (l, t), (l, t + length), thickness)
    # Top-right
    pygame.draw.line(surf, color, (r, t), (r - length, t), thickness)
    pygame.draw.line(surf, color, (r, t), (r, t + length), thickness)
    # Bottom-left
    pygame.draw.line(surf, color, (l, b), (l + length, b), thickness)
    pygame.draw.line(surf, color, (l, b), (l, b - length), thickness)
    # Bottom-right
    pygame.draw.line(surf, color, (r, b), (r - length, b), thickness)
    pygame.draw.line(surf, color, (r, b), (r, b - length), thickness)


def draw_game_button(
    surf: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    accent: tuple[int, int, int] = PALETTE["cyan"],
    hovered: bool = False,
    pressed: bool = False,
    font_size: int = 13,
    bold: bool = True,
    primary: bool = False,
    hover_t: float = 0.0,
) -> None:
    """Modern native game button: ambient shadow, glow halo, glass sheen, press offset, corner ticks."""
    off_y = 2 if pressed else 0
    shrink = 2 if pressed else 0
    r = rect.inflate(-shrink, -shrink).move(0, off_y)
    ht = max(hover_t, 1.0 if hovered else 0.0)

    # Soft shadow when raised
    if not pressed:
        sh = pygame.Surface((r.w + 10, r.h + 10), pygame.SRCALPHA)
        pygame.draw.rect(sh, (0, 0, 0, 110), (5, 7, r.w, r.h), border_radius=7)
        surf.blit(sh, (r.x - 5, r.y - 4))

    # Neon glow halo on hover or primary CTA
    if ht > 0.05 or primary:
        alpha = int(18 + 34 * ht) if primary else int(38 * ht)
        draw_glow_rect(surf, r, accent, radius=6, layers=3, spread=3, max_alpha=alpha)

    # Layered dark glass surface
    base_top = _lerp_color((20, 30, 44), _lerp_color((26, 44, 62), accent, 0.24), max(ht, 0.28 if primary else 0.0))
    base_bot = _lerp_color((11, 16, 25), _lerp_color((15, 25, 38), accent, 0.14), max(ht, 0.20 if primary else 0.0))

    btn_surf = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
    pygame.draw.rect(btn_surf, (*base_bot, 240), (0, 0, r.w, r.h), border_radius=6)
    # Upper half glass sheen
    sheen_h = max(6, r.h // 2)
    pygame.draw.rect(btn_surf, (*base_top, 235), (0, 0, r.w, sheen_h), border_top_left_radius=6, border_top_right_radius=6)
    # Crisp 1px top specular highlight
    spec_col = _lerp_color((90, 125, 160), accent, 0.45 + 0.35 * ht)
    pygame.draw.line(btn_surf, (*spec_col, 150), (8, 1), (r.w - 9, 1), 1)
    # Subtle left accent indicator bar on primary buttons
    if primary:
        pygame.draw.rect(btn_surf, (*accent, 210), (0, 6, 3, r.h - 12), border_radius=2)
    surf.blit(btn_surf, r.topleft)

    # Outer border
    border_col = _lerp_color(PALETTE["border_hi"], accent, 0.35 + 0.65 * ht if primary else ht * 0.95)
    pygame.draw.rect(surf, border_col, r, 1, border_radius=6)

    # Terminal Noir corner ticks on hover / primary
    if ht > 0.25 or primary:
        draw_corner_ticks(surf, r, accent, length=6, thickness=2 if ht > 0.5 else 1)

    # Label text with crisp subtle shadow for depth
    font = get_font(font_size, bold=bold)
    text_col = _lerp_color(PALETTE["text"], accent, 0.55 * ht if not primary else 0.2 + 0.5 * ht)
    shadow = font.render(label, True, (0, 0, 0))
    txt = font.render(label, True, text_col)
    tx = r.centerx - txt.get_width() // 2
    ty = r.centery - txt.get_height() // 2
    surf.blit(shadow, (tx, ty + 1))
    surf.blit(txt, (tx, ty))


def draw_app_icon(
    surf: pygame.Surface,
    app_id: str,
    cx: int,
    cy: int,
    size: int = 38,
    hovered: bool = False,
) -> None:
    """Clean Linux/OS-style desktop icons (borderless solid matte silhouettes, zero browser-card glow)."""
    accents = {
        "terminal": (80, 220, 140),
        "missions": (76, 194, 232),
        "files": (224, 178, 72),
        "editor": (96, 165, 235),
        "browser": (64, 196, 188),
        "netmap": (148, 130, 228),
        "vex": (80, 210, 165),
        "shop": (232, 176, 78),
        "mail": (92, 188, 228),
        "arsenal": (92, 208, 152),
        "blitz": (240, 194, 62),
        "attack": (226, 72, 92),
        "radio": (168, 128, 232),
        "city": (86, 192, 218),
    }
    acc = accents.get(app_id, PALETTE["cyan"])
    # Subtle soft drop shadow only (no glossy rounded browser box!)
    sh = pygame.Surface((size, size), pygame.SRCALPHA)
    pygame.draw.circle(sh, (0, 0, 0, 95), (size // 2, size // 2 + 2), size // 2 - 4)
    surf.blit(sh, (cx - size // 2, cy - size // 2))
    box = pygame.Rect(cx - size // 2, cy - size // 2, size, size)
    if hovered:
        # Clean OS selection highlight ring
        sel = pygame.Surface((size + 6, size + 6), pygame.SRCALPHA)
        pygame.draw.rect(sel, (255, 255, 255, 20), sel.get_rect(), border_radius=5)
        surf.blit(sel, (box.x - 3, box.y - 3))

    if app_id == "terminal":
        # Mini console prompt >_
        pygame.draw.lines(surf, acc, False, [(cx - 10, cy - 6), (cx - 3, cy), (cx - 10, cy + 6)], 2)
        pygame.draw.line(surf, PALETTE["text"], (cx + 1, cy + 6), (cx + 10, cy + 6), 2)
        # Tiny top window bar dot
        pygame.draw.line(surf, (40, 70, 80), (box.x + 6, box.y + 6), (box.right - 6, box.y + 6), 1)
    elif app_id == "missions":
        # Connected roadmap nodes
        pts = [(cx - 9, cy + 8), (cx, cy - 1), (cx + 9, cy - 9), (cx + 9, cy + 8)]
        pygame.draw.line(surf, PALETTE["border_hi"], pts[0], pts[1], 2)
        pygame.draw.line(surf, acc, pts[1], pts[2], 2)
        pygame.draw.line(surf, PALETTE["border_hi"], pts[1], pts[3], 2)
        for i, p in enumerate(pts):
            col = acc if i in (1, 2) else PALETTE["text"]
            pygame.draw.circle(surf, col, p, 3 if i != 2 else 4)
            pygame.draw.circle(surf, (8, 12, 18), p, 1)
    elif app_id == "files":
        # Stylized folder glyph
        pygame.draw.rect(surf, acc, (cx - 12, cy - 9, 11, 5), border_top_left_radius=2, border_top_right_radius=2)
        pygame.draw.rect(surf, _lerp_color(acc, (20, 26, 36), 0.35), (cx - 12, cy - 5, 24, 15), border_radius=3)
        pygame.draw.rect(surf, acc, (cx - 12, cy - 5, 24, 15), 1, border_radius=3)
        pygame.draw.line(surf, (255, 240, 190), (cx - 8, cy + 1), (cx + 8, cy + 1), 1)
    elif app_id == "editor":
        # Code document with syntax lines
        pygame.draw.rect(surf, (18, 28, 42), (cx - 10, cy - 12, 20, 24), border_radius=3)
        pygame.draw.rect(surf, acc, (cx - 10, cy - 12, 20, 24), 1, border_radius=3)
        pygame.draw.line(surf, PALETTE["green"], (cx - 6, cy - 6), (cx + 2, cy - 6), 2)
        pygame.draw.line(surf, acc, (cx - 6, cy - 1), (cx + 6, cy - 1), 2)
        pygame.draw.line(surf, PALETTE["amber"], (cx - 4, cy + 4), (cx + 4, cy + 4), 2)
        pygame.draw.line(surf, PALETTE["muted"], (cx - 6, cy + 9), (cx + 1, cy + 9), 2)
    elif app_id == "browser":
        # Globe/radar circle with meridians
        pygame.draw.circle(surf, acc, (cx, cy), 11, 2)
        pygame.draw.ellipse(surf, acc, (cx - 5, cy - 11, 10, 22), 1)
        pygame.draw.line(surf, acc, (cx - 11, cy), (cx + 11, cy), 1)
        pygame.draw.circle(surf, PALETTE["green"], (cx + 8, cy - 8), 3)
    elif app_id == "netmap":
        # Hex mesh topology
        ring = []
        for i in range(6):
            ang = math.radians(i * 60 - 30)
            ring.append((int(cx + math.cos(ang) * 10), int(cy + math.sin(ang) * 10)))
        pygame.draw.polygon(surf, acc, ring, 1)
        for p in ring[::2]:
            pygame.draw.line(surf, (90, 110, 180), (cx, cy), p, 1)
            pygame.draw.circle(surf, PALETTE["text"], p, 2)
        pygame.draw.circle(surf, PALETTE["cyan"], (cx, cy), 3)
    elif app_id == "vex":
        # Neural diamond core
        diamond = [(cx, cy - 11), (cx + 10, cy), (cx, cy + 11), (cx - 10, cy)]
        pygame.draw.polygon(surf, (16, 46, 42), diamond)
        pygame.draw.polygon(surf, acc, diamond, 2)
        pygame.draw.circle(surf, PALETTE["cyan"], (cx, cy), 3)
        pygame.draw.circle(surf, (255, 255, 255), (cx, cy), 1)
    elif app_id == "shop":
        # Stylized cyber crate / bag
        pygame.draw.rect(surf, (38, 28, 12), (cx - 10, cy - 4, 20, 15), border_radius=3)
        pygame.draw.rect(surf, acc, (cx - 10, cy - 4, 20, 15), 2, border_radius=3)
        pygame.draw.arc(surf, acc, (cx - 6, cy - 11, 12, 12), 0, math.pi, 2)
        pygame.draw.circle(surf, PALETTE["green"], (cx, cy + 3), 2)
    elif app_id == "mail":
        # Sleek neon envelope
        pygame.draw.rect(surf, (14, 30, 44), (cx - 11, cy - 8, 22, 16), border_radius=3)
        pygame.draw.rect(surf, acc, (cx - 11, cy - 8, 22, 16), 2, border_radius=3)
        pygame.draw.lines(surf, acc, False, [(cx - 10, cy - 7), (cx, cy + 1), (cx + 10, cy - 7)], 2)
    elif app_id == "arsenal":
        # Security shield + sword tick
        pts = [(cx, cy - 11), (cx + 10, cy - 6), (cx + 8, cy + 5), (cx, cy + 12), (cx - 8, cy + 5), (cx - 10, cy - 6)]
        pygame.draw.polygon(surf, (14, 36, 34), pts)
        pygame.draw.polygon(surf, PALETTE["green"], pts, 2)
        pygame.draw.line(surf, PALETTE["cyan"], (cx - 4, cy + 4), (cx + 5, cy - 5), 2)
    elif app_id == "blitz":
        # Electric lightning bolt
        pts = [(cx + 2, cy - 12), (cx - 6, cy + 1), (cx, cy + 1), (cx - 2, cy + 12), (cx + 6, cy - 1), (cx, cy - 1)]
        pygame.draw.polygon(surf, PALETTE["amber"], pts)
    elif app_id == "attack":
        # Red alert warning triangle
        pts = [(cx, cy - 11), (cx + 11, cy + 9), (cx - 11, cy + 9)]
        pygame.draw.polygon(surf, (46, 12, 22), pts)
        pygame.draw.polygon(surf, PALETTE["red"], pts, 2)
        pygame.draw.line(surf, PALETTE["red"], (cx, cy - 4), (cx, cy + 3), 2)
        pygame.draw.circle(surf, PALETTE["red"], (cx, cy + 6), 1)
    elif app_id == "radio":
        # Neon music note
        pygame.draw.circle(surf, PALETTE["purple"], (cx - 5, cy + 6), 4)
        pygame.draw.circle(surf, PALETTE["cyan"], (cx + 6, cy + 4), 4)
        pygame.draw.line(surf, PALETTE["purple"], (cx - 1, cy + 6), (cx - 1, cy - 8), 2)
        pygame.draw.line(surf, PALETTE["cyan"], (cx + 10, cy + 4), (cx + 10, cy - 10), 2)
        pygame.draw.line(surf, PALETTE["text"], (cx - 1, cy - 8), (cx + 10, cy - 10), 2)
    elif app_id == "city":
        # Skyline silhouette
        pygame.draw.rect(surf, PALETTE["cyan"], (cx - 10, cy - 4, 6, 15), 1)
        pygame.draw.rect(surf, PALETTE["green"], (cx - 3, cy - 11, 7, 22), 1)
        pygame.draw.rect(surf, PALETTE["amber"], (cx + 5, cy - 1, 6, 12), 1)


def draw_glass_window_chrome(
    surf: pygame.Surface,
    rect: pygame.Rect,
    title: str,
    focused: bool,
    min_r: pygame.Rect,
    max_r: pygame.Rect,
    close_r: pygame.Rect,
    mpos: tuple[int, int],
) -> None:
    """Deep shadow, translucent frosted glass header, glowing active border and hover window controls."""
    # Deep multi-pass ambient drop shadow
    sh = pygame.Surface((rect.w + 32, rect.h + 32), pygame.SRCALPHA)
    for i, a in ((14, 24), (10, 38), (6, 62), (2, 88)):
        pygame.draw.rect(sh, (0, 0, 0, a), (16 - i, 18 - i + 4, rect.w + i * 2, rect.h + i * 2), border_radius=12)
    surf.blit(sh, (rect.x - 16, rect.y - 16))

    # Subtle outer halo on focused window
    if focused:
        draw_glow_rect(surf, rect, PALETTE["cyan"], radius=9, layers=2, spread=3, max_alpha=24)

    # Window body glass backing (high opacity prevents text bleed-through when windows overlap)
    body_s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    pygame.draw.rect(body_s, (10, 15, 23, 253 if focused else 248), (0, 0, rect.w, rect.h), border_radius=9)
    surf.blit(body_s, rect.topleft)

    # Frosted glass title bar (32px)
    tr = pygame.Rect(rect.x, rect.y, rect.w, 32)
    hdr = pygame.Surface((tr.w, tr.h), pygame.SRCALPHA)
    top_col = (24, 38, 56, 245) if focused else (16, 23, 34, 235)
    bot_col = (14, 22, 34, 240) if focused else (12, 18, 28, 230)
    pygame.draw.rect(hdr, bot_col, (0, 0, tr.w, tr.h), border_top_left_radius=9, border_top_right_radius=9)
    pygame.draw.rect(hdr, top_col, (0, 0, tr.w, 16), border_top_left_radius=9, border_top_right_radius=9)
    # Glossy top highlight hairline
    pygame.draw.line(hdr, (90, 160, 200, 110 if focused else 50), (14, 1), (tr.w - 15, 1), 1)
    # Focused accent strip across top
    if focused:
        pygame.draw.line(hdr, (*PALETTE["green"], 210), (18, 0), (140, 0), 2)
    surf.blit(hdr, tr.topleft)

    # Borders & separator
    border = PALETTE["cyan"] if focused else PALETTE["border_hi"]
    pygame.draw.rect(surf, border, rect, 1, border_radius=9)
    pygame.draw.line(surf, border if focused else PALETTE["border"], (tr.x + 1, tr.bottom), (tr.right - 2, tr.bottom), 1)

    # Small glowing status dot left of title
    dot_col = PALETTE["green"] if focused else PALETTE["dim"]
    pygame.draw.circle(surf, dot_col, (tr.x + 14, tr.centery), 3)
    surf.blit(
        get_font(13, bold=True).render(title, True, PALETTE["text"] if focused else PALETTE["muted"]),
        (tr.x + 26, tr.y + 8),
    )

    # Window control buttons with hover glow
    controls = (
        (min_r, "−", PALETTE["amber"], (48, 38, 12)),
        (max_r, "□", PALETTE["cyan"], (14, 42, 54)),
        (close_r, "×", PALETTE["red"], (60, 18, 30)),
    )
    for rr, sym, col, fill_bg in controls:
        hov = rr.collidepoint(mpos)
        if hov:
            pygame.draw.rect(surf, fill_bg, rr, border_radius=5)
            pygame.draw.rect(surf, col, rr, 1, border_radius=5)
        else:
            pygame.draw.rect(surf, (18, 26, 38), rr, border_radius=5)
            pygame.draw.rect(surf, PALETTE["border"], rr, 1, border_radius=5)
        st = get_font(12, bold=True).render(sym, True, col if hov else PALETTE["muted"])
        surf.blit(st, st.get_rect(center=rr.center))


def draw_resize_grip(surf: pygame.Surface, rect: pygame.Rect, focused: bool) -> None:
    """Crisp tactical diagonal dot grip in bottom-right corner."""
    col = PALETTE["cyan"] if focused else PALETTE["dim"]
    for i in range(3):
        pygame.draw.line(
            surf, col,
            (rect.right - 13 + i * 4, rect.bottom - 3),
            (rect.right - 3, rect.bottom - 13 + i * 4),
            1,
        )


def build_desktop_wallpaper(w: int = VIRTUAL_W, h: int = VIRTUAL_H) -> pygame.Surface:
    """Cached atmospheric Terminal Noir ATX-OS wallpaper."""
    surf = pygame.Surface((w, h))
    # Smooth dark navy vertical gradient
    for y in range(h):
        t = y / max(1, h - 1)
        col = _lerp_color((6, 10, 17), (10, 16, 26), t)
        pygame.draw.line(surf, col, (0, y), (w, y))

    # Subtle radial cyan/teal ambient glow near center-right
    glow = pygame.Surface((w, h), pygame.SRCALPHA)
    for r, a in ((460, 8), (340, 10), (220, 12), (120, 10)):
        pygame.draw.circle(glow, (0, 210, 255, a), (int(w * 0.62), int(h * 0.44)), r)
    for r, a in ((360, 7), (240, 8)):
        pygame.draw.circle(glow, (0, 245, 155, a), (int(w * 0.24), int(h * 0.72)), r)
    surf.blit(glow, (0, 0))

    # Subtle dotted tactical matrix
    dot_col = (24, 38, 56)
    for x in range(22, w, 44):
        for y in range(22, h, 44):
            surf.set_at((x, y), dot_col)
            if x + 1 < w:
                surf.set_at((x + 1, y), dot_col)

    # Fine diagonal accent lines in top-right corner
    acc_surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(5):
        pygame.draw.line(acc_surf, (0, 210, 255, 18), (w - 280 + i * 34, 0), (w, 280 - i * 34), 1)
    surf.blit(acc_surf, (0, 0))

    # Sleek watermark emblem bottom-right
    wm = get_font(58, bold=True).render("ATX-OS", True, (18, 34, 52))
    surf.blit(wm, (w - 252, h - 126))
    sub = get_font(12, bold=True).render("ZERO-DAY PROTOCOL  //  KERNEL v9.0", True, (28, 52, 74))
    surf.blit(sub, (w - 250, h - 66))
    return surf
