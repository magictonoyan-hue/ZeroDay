"""TitleScene (HD 1280x720): live atmospheric room behind a sleek glowing title card."""
from __future__ import annotations

import random
import pygame

from game.sprites import draw_pixel_character, draw_pixel_room
from game.theme import PALETTE, VIRTUAL_H, VIRTUAL_W, get_font
from game.ui import PixelButton


class TitleScene:
    def __init__(self, engine) -> None:
        self.engine = engine
        self._t = 0.0
        self._rain = [[random.uniform(315, 965), random.uniform(60, 385), random.uniform(210, 340)] for _ in range(60)]
        self._steam = [[random.random(), random.random()] for _ in range(9)]
        self._lightning = 0.0

        self.btn_continue = PixelButton(pygame.Rect(440, 356, 400, 50), "▸  CONTINUE", PALETTE["green"], 16, primary=True)
        self.btn_new = PixelButton(pygame.Rect(440, 420, 192, 42), "NEW CAREER", PALETTE["cyan"], 13)
        self.btn_endless = PixelButton(pygame.Rect(648, 420, 192, 42), "ENDLESS LAB", PALETTE["amber"], 13)
        self.btn_lang = PixelButton(pygame.Rect(1148, 22, 108, 36), "RU | EN", PALETTE["cyan"], 13)

    def handle_event(self, event: pygame.event.Event, mpos: tuple[int, int]) -> None:
        sfx = self.engine.sfx
        if self.btn_continue.handle_event(event, mpos, sfx):
            self.engine.sfx.play("boot")
            self.engine.switch_scene("room")
        elif self.btn_new.handle_event(event, mpos, sfx):
            self.engine.active_mission = None
            self.engine.active_workspace = None
            self.engine.db.set_setting("difficulty", "zero")
            self.engine.sfx.play("boot")
            self.engine.switch_scene("room")
        elif self.btn_endless.handle_event(event, mpos, sfx):
            self.engine.switch_scene("desktop")
        elif self.btn_lang.handle_event(event, mpos, sfx):
            lang = self.engine.i18n.toggle()
            self.engine.db.set_setting("language", lang)

    def update(self, dt: float) -> None:
        self._t += dt
        for d in self._rain:
            d[1] += d[2] * dt
            d[0] -= 62 * dt
            if d[1] > 392 or d[0] < 310:
                d[0] = random.uniform(315, 985)
                d[1] = 56
        for s in self._steam:
            s[1] += dt * 0.42
            if s[1] > 1.0:
                s[1] = 0.0
        if self._lightning > 0:
            self._lightning = max(0.0, self._lightning - dt * 2.2)
        elif random.random() < dt * 0.12:
            self._lightning = 0.45
        for b in (self.btn_continue, self.btn_new, self.btn_endless, self.btn_lang):
            b.update(dt)

    def draw(self, surf: pygame.Surface) -> None:
        from game.gfx import draw_corner_ticks, draw_glow_rect

        draw_pixel_room(surf, self._t, self._rain, self._steam, monitors=3, lightning=self._lightning)
        draw_pixel_character(surf, 536, 540, state="typing", t=self._t, facing=1)

        dim = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
        dim.fill((5, 8, 14, 146))
        surf.blit(dim, (0, 0))

        # Sleek HD frosted card with ambient glow & Terminal Noir brackets
        card = pygame.Rect(386, 194, 508, 306)
        draw_glow_rect(surf, card, PALETTE["cyan"], radius=14, layers=4, spread=4, max_alpha=28)
        card_bg = pygame.Surface((card.w, card.h), pygame.SRCALPHA)
        pygame.draw.rect(card_bg, (9, 14, 23, 236), (0, 0, card.w, card.h), border_radius=12)
        pygame.draw.rect(card_bg, (20, 34, 50, 140), (0, 0, card.w, 64), border_top_left_radius=12, border_top_right_radius=12)
        surf.blit(card_bg, card.topleft)
        pygame.draw.rect(surf, PALETTE["border_hi"], card, 1, border_radius=12)
        pygame.draw.line(surf, PALETTE["green"], (card.x + 36, card.y), (card.right - 36, card.y), 2)
        draw_corner_ticks(surf, card, PALETTE["cyan"], length=16, thickness=2, pad=8)

        # Tiny pulsing status tag inside top of card
        pulse_col = PALETTE["green"] if int(self._t * 2) % 2 == 0 else PALETTE["teal"]
        pygame.draw.circle(surf, pulse_col, (card.centerx - 88, card.y + 30), 3)
        surf.blit(get_font(11, bold=True).render("SYSTEM READY  ·  OFFLINE", True, PALETTE["muted"]), (card.centerx - 76, card.y + 23))

        t_shadow = get_font(33, bold=True).render("ZERO-DAY PROTOCOL", True, (0, 0, 0))
        t_surf = get_font(33, bold=True).render("ZERO-DAY PROTOCOL", True, PALETTE["green"])
        surf.blit(t_shadow, t_shadow.get_rect(center=(VIRTUAL_W // 2, 268)))
        surf.blit(t_surf, t_surf.get_rect(center=(VIRTUAL_W // 2, 266)))
        s_surf = get_font(14, bold=True).render("Zero-to-Master Edition  //  ATX-OS", True, PALETTE["cyan"])
        surf.blit(s_surf, s_surf.get_rect(center=(VIRTUAL_W // 2, 310)))

        for b in (self.btn_continue, self.btn_new, self.btn_endless, self.btn_lang):
            b.draw(surf)

        v_surf = get_font(12, bold=True).render("NATIVE HD 1280×720  ·  283 MISSIONS  ·  OFFLINE RAG", True, PALETTE["dim"])
        surf.blit(v_surf, (24, VIRTUAL_H - 28))
        r_surf = get_font(12, bold=True).render("BUILD v9.0", True, PALETTE["dim"])
        surf.blit(r_surf, (VIRTUAL_W - 102, VIRTUAL_H - 28))
