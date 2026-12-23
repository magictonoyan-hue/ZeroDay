"""RoomScene (HD 1280x720): interactive living room with WASD/click walking and soft HUD."""
from __future__ import annotations

import random
import pygame

from game.sprites import draw_pixel_character, draw_pixel_room
from game.theme import PALETTE, VIRTUAL_W, get_font


class RoomScene:
    FLOOR_Y = 540

    def __init__(self, engine) -> None:
        self.engine = engine
        self._t = 0.0
        self.char_x = 440.0
        self.target_x = 440.0
        self.facing = 1
        self.state = "idle"
        self.pending = ""
        self.action_timer = 0.0
        self.bubble = ""
        self.bubble_t = 0.0
        self.hover = ""
        self._rain = [[random.uniform(315, 965), random.uniform(60, 385), random.uniform(210, 340)] for _ in range(60)]
        self._steam = [[random.random(), random.random()] for _ in range(9)]

        self.zones = {
            "bed": pygame.Rect(38, 452, 246, 92),
            "pc": pygame.Rect(426, 376, 382, 168),
            "coffee": pygame.Rect(856, 420, 146, 122),
            "stickers": pygame.Rect(1018, 126, 212, 124),
        }

    def on_enter(self) -> None:
        self.state = "idle"
        self.pending = ""
        self.bubble = "Кликни на ПК, чтобы войти в ATX-OS!" if self.engine.i18n.lang == "ru" else "Click the PC to enter ATX-OS!"
        self.bubble_t = 3.8

    def _say(self, text: str, dur: float = 2.8) -> None:
        self.bubble = text
        self.bubble_t = dur

    def handle_event(self, event: pygame.event.Event, mpos: tuple[int, int]) -> None:
        if event.type == pygame.MOUSEMOTION:
            self.hover = ""
            for name, r in self.zones.items():
                if r.collidepoint(mpos):
                    self.hover = name
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for name, r in self.zones.items():
                if r.collidepoint(mpos):
                    self.engine.sfx.play("click")
                    self._trigger(name)
                    return
            self.pending = ""
            self.target_x = max(84.0, min(1160.0, float(mpos[0])))
            self.state = "walking"
            self.facing = 1 if self.target_x >= self.char_x else -1

    def _trigger(self, zone: str) -> None:
        if zone == "stickers":
            self._say("Ачивки и стикеры освоенных инструментов!")
            return
        self.pending = zone
        anchors = {"pc": 536.0, "coffee": 882.0, "bed": 196.0}
        self.target_x = anchors[zone]
        if abs(self.target_x - self.char_x) > 14:
            self.state = "walking"
            self.facing = 1 if self.target_x >= self.char_x else -1
        else:
            self._arrive()

    def _arrive(self) -> None:
        act = self.pending
        self.pending = ""
        if act == "pc":
            self.state = "typing"
            self.facing = 1
            self.engine.sfx.play("boot")
            self.engine.switch_scene("desktop")
        elif act == "coffee":
            self.state = "drinking_coffee"
            self.action_timer = 1.9
            self.engine.sfx.play("coffee")
            needs = self.engine.db.get_needs()
            needs["focus"] = min(100.0, needs["focus"] + 20.0)
            needs["caffeine"] = min(100.0, needs["caffeine"] + 25.0)
            self.engine.db.save_needs(**needs)
            self._say("+Фокус! Горячий кофе." if self.engine.i18n.lang == "ru" else "+Focus! Hot coffee.")
            self.engine.spawn_sparks(self.char_x, self.FLOOR_Y - 78, PALETTE["amber"], 14)
        elif act == "bed":
            self.action_timer = 1.9
            needs = self.engine.db.get_needs()
            needs["energy"] = 100.0
            needs["caffeine"] = max(0.0, needs["caffeine"] - 30.0)
            self.engine.db.save_needs(**needs)
            self._say("Энергия восстановлена!" if self.engine.i18n.lang == "ru" else "Energy restored!")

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
        if self.bubble_t > 0:
            self.bubble_t -= dt
            if self.bubble_t <= 0:
                self.bubble = ""

        keys = pygame.key.get_pressed()
        mv = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
        if mv != 0:
            self.pending = ""
            self.char_x = max(84.0, min(1160.0, self.char_x + mv * 215.0 * dt))
            self.target_x = self.char_x
            self.facing = 1 if mv > 0 else -1
            self.state = "walking"
        elif self.state == "walking":
            diff = self.target_x - self.char_x
            step = 240.0 * dt
            if abs(diff) <= step:
                self.char_x = self.target_x
                if self.pending:
                    self._arrive()
                else:
                    self.state = "idle"
            else:
                self.char_x += step if diff > 0 else -step
                self.facing = 1 if diff > 0 else -1
        elif self.action_timer > 0:
            self.action_timer -= dt
            if self.action_timer <= 0:
                self.state = "idle"

    def draw(self, surf: pygame.Surface) -> None:
        from app.core.achievements import list_unlocked
        xp = int(self.engine.db.get_profile().get("xp", 0))
        monitors = 3 if xp >= 1200 else (2 if xp >= 300 else 1)
        stickers = [a.sticker for a in list_unlocked(self.engine.db)]
        draw_pixel_room(surf, self._t, self._rain, self._steam, monitors=monitors, stickers=stickers, hover_zone=self.hover)
        draw_pixel_character(surf, self.char_x, self.FLOOR_Y, state=self.state, t=self._t, facing=self.facing)

        if self.hover:
            labels = {
                "pc": "▸ Сесть за компьютер (ATX-OS)" if self.engine.i18n.lang == "ru" else "▸ Sit at PC (ATX-OS)",
                "coffee": "▸ Выпить кофе (+Фокус)" if self.engine.i18n.lang == "ru" else "▸ Drink Coffee (+Focus)",
                "bed": "▸ Отдохнуть (+Энергия)" if self.engine.i18n.lang == "ru" else "▸ Rest (+Energy)",
                "stickers": "▸ Ачивки и инструменты" if self.engine.i18n.lang == "ru" else "▸ Achievements & Tools",
            }
            zr = self.zones[self.hover]
            txt = get_font(14, bold=True).render(labels[self.hover], True, PALETTE["green"])
            surf.blit(txt, txt.get_rect(center=(zr.centerx, zr.y - 18)))

        if self.bubble:
            f = get_font(13)
            bw = min(420, f.size(self.bubble)[0] + 28)
            bx = max(16, min(VIRTUAL_W - bw - 16, int(self.char_x - bw // 2)))
            by = self.FLOOR_Y - 156
            pygame.draw.rect(surf, (10, 16, 26), (bx, by, bw, 34), border_radius=8)
            pygame.draw.rect(surf, PALETTE["teal"], (bx, by, bw, 34), 1, border_radius=8)
            surf.blit(f.render(self.bubble, True, PALETTE["text"]), (bx + 14, by + 9))

        # Crisp HD corner HUD
        needs = self.engine.db.get_needs()
        cr = int(self.engine.db.get_room_state().get("credits", 0))
        hud = pygame.Rect(18, 16, 310, 60)
        pygame.draw.rect(surf, (10, 15, 24), hud, border_radius=8)
        pygame.draw.rect(surf, PALETTE["border_hi"], hud, 1, border_radius=8)
        f12 = get_font(12, bold=True)
        surf.blit(f12.render("EN", True, PALETTE["green"]), (30, 26))
        pygame.draw.rect(surf, (20, 30, 44), (60, 28, 118, 10), border_radius=4)
        pygame.draw.rect(surf, PALETTE["green"], (60, 28, int(118 * needs["energy"] / 100), 10), border_radius=4)
        surf.blit(f12.render("FC", True, PALETTE["cyan"]), (30, 48))
        pygame.draw.rect(surf, (20, 30, 44), (60, 50, 118, 10), border_radius=4)
        pygame.draw.rect(surf, PALETTE["cyan"], (60, 50, int(118 * needs["focus"] / 100), 10), border_radius=4)
        surf.blit(f12.render(f"{xp} XP", True, PALETTE["green"]), (200, 26))
        surf.blit(f12.render(f"{cr} CR", True, PALETTE["amber"]), (200, 48))
