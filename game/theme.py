"""Native HD 1280x720 palette, smooth TTF fonts and subtle CRT vignette overlay."""
from __future__ import annotations

from pathlib import Path
import pygame

VIRTUAL_W = 1280
VIRTUAL_H = 720

PALETTE = {
    "bg": (7, 10, 15),
    "wall_top": (8, 13, 22),
    "wall_bot": (13, 21, 34),
    "floor_top": (12, 20, 32),
    "floor_bot": (5, 8, 13),
    "panel": (13, 18, 26),
    "panel_alt": (19, 27, 38),
    "hover": (27, 38, 54),
    "border": (31, 45, 64),
    "border_hi": (48, 72, 102),
    "text": (230, 237, 243),
    "muted": (142, 154, 170),
    "dim": (88, 102, 120),
    "green": (0, 245, 155),
    "cyan": (0, 210, 255),
    "teal": (30, 227, 207),
    "amber": (255, 184, 0),
    "red": (255, 51, 102),
    "purple": (168, 85, 247),
    "black": (0, 0, 0),
    "term_bg": (5, 8, 13),
}

_FONT_CACHE: dict[tuple[int, bool], pygame.font.Font] = {}
_FONT_CANDIDATES = [
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
    Path("/System/Library/Fonts/Menlo.ttc"),
    Path("C:/Windows/Fonts/consola.ttf"),
]
_FONT_BOLD_CANDIDATES = [
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"),
    Path("/System/Library/Fonts/Menlo.ttc"),
    Path("C:/Windows/Fonts/consolab.ttf"),
]


def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    cands = _FONT_BOLD_CANDIDATES if bold else _FONT_CANDIDATES
    for path in cands:
        if path.exists():
            try:
                font = pygame.font.Font(str(path), size)
                _FONT_CACHE[key] = font
                return font
            except Exception:
                continue
    font = pygame.font.SysFont("consolas,menlo,dejavusansmono,monospace", size, bold=bold)
    _FONT_CACHE[key] = font
    return font


def build_crt_overlay(w: int = VIRTUAL_W, h: int = VIRTUAL_H) -> pygame.Surface:
    """Create ultra-subtle HD scanlines + soft cinematic corner vignette."""
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    for y in range(0, h, 3):
        pygame.draw.line(surf, (0, 0, 0, 11), (0, y), (w, y))
    bands = 24
    for i in range(bands):
        alpha = int(((bands - i) / bands) ** 2.1 * 64)
        pygame.draw.rect(surf, (0, 0, 0, alpha), (i * 3, i * 2, w - i * 6, h - i * 4), 3)
    return surf
