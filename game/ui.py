"""Tactile pixel-art UI helpers: press-offset buttons, Markdown cleaner, word-wrap."""
from __future__ import annotations

import json
import re
from pathlib import Path
import pygame

from app.core.paths import resource_path
from game.theme import PALETTE, get_font

LOCALES_DIR = resource_path("locales")


class LiteI18n:
    """Zero-Qt bilingual helper reusing locales/ru.json & locales/en.json."""

    def __init__(self, lang: str = "ru") -> None:
        self.lang = lang if lang in ("ru", "en") else "ru"
        self._dicts: dict[str, dict[str, str]] = {}
        for code in ("ru", "en"):
            p = LOCALES_DIR / f"{code}.json"
            self._dicts[code] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    def toggle(self) -> str:
        self.lang = "en" if self.lang == "ru" else "ru"
        return self.lang

    def t(self, key: str) -> str:
        return self._dicts.get(self.lang, {}).get(key) or self._dicts.get("ru", {}).get(key) or key


def strip_md(text: str) -> str:
    """Remove raw markdown markers (** and backticks) cleanly for crisp game rendering."""
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return text


def wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        if not raw.strip():
            lines.append("")
            continue
        words = raw.split(" ")
        cur = ""
        for w in words:
            cand = f"{cur} {w}".strip()
            if font.size(cand)[0] <= max_width:
                cur = cand
            else:
                if cur:
                    lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
    return lines


class PixelButton:
    """Tactile button with 1px hover glow and 2px physical press offset."""

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        accent: tuple[int, int, int] = PALETTE["cyan"],
        font_size: int = 10,
        bold: bool = True,
    ) -> None:
        self.rect = rect.copy()
        self.label = label
        self.accent = accent
        self.font_size = font_size
        self.bold = bold
        self.hovered = False
        self.pressed = False

    def handle_event(self, event: pygame.event.Event, mpos: tuple[int, int], sfx=None) -> bool:
        was_hover = self.hovered
        self.hovered = self.rect.collidepoint(mpos)
        if self.hovered and not was_hover and sfx:
            sfx.play("hover")

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.hovered:
            self.pressed = True
            return False
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            clicked = self.pressed and self.hovered
            self.pressed = False
            if clicked and sfx:
                sfx.play("click")
            return clicked
        return False

    def draw(self, surf: pygame.Surface) -> None:
        off = 1 if self.pressed else 0
        r = self.rect.move(0, off)
        # Drop shadow when not pressed
        if not self.pressed:
            pygame.draw.rect(surf, (0, 0, 0), self.rect.move(1, 2), border_radius=2)
        bg = PALETTE["hover"] if self.hovered else PALETTE["panel_alt"]
        border = self.accent if self.hovered else PALETTE["border_hi"]
        pygame.draw.rect(surf, bg, r, border_radius=2)
        pygame.draw.rect(surf, border, r, 1, border_radius=2)
        font = get_font(self.font_size, bold=self.bold)
        col = self.accent if self.hovered else PALETTE["text"]
        txt = font.render(self.label, True, col)
        surf.blit(txt, txt.get_rect(center=r.center))
