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
    """Modern Terminal Noir button: smooth glow halo, glass sheen, corner ticks, tactile press."""

    def __init__(
        self,
        rect: pygame.Rect,
        label: str,
        accent: tuple[int, int, int] = PALETTE["cyan"],
        font_size: int = 12,
        bold: bool = True,
        primary: bool = False,
    ) -> None:
        self.rect = rect.copy()
        self.label = label
        self.accent = accent
        self.font_size = font_size
        self.bold = bold
        self.primary = primary
        self.hovered = False
        self.pressed = False
        self.hover_t = 0.0

    def update(self, dt: float) -> None:
        target = 1.0 if self.hovered else 0.0
        speed = 11.0 if self.hovered else 7.5
        self.hover_t += (target - self.hover_t) * min(1.0, dt * speed)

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
        from game.gfx import draw_game_button
        draw_game_button(
            surf,
            self.rect,
            self.label,
            accent=self.accent,
            hovered=self.hovered,
            pressed=self.pressed,
            font_size=self.font_size,
            bold=self.bold,
            primary=self.primary,
            hover_t=self.hover_t,
        )
