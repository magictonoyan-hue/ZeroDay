"""RoomScene (HD 1280x720): interactive living room with WASD/click walking and soft HUD."""
from __future__ import annotations

import random
import pygame

from game.sprites import draw_pixel_character, draw_pixel_room
from game.theme import PALETTE, VIRTUAL_W, get_font


class RoomScene:
    FLOOR_Y = 582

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
        self._bg_png: pygame.Surface | None = None
        self._char_png: pygame.Surface | None = None
        self._char_png_flip: pygame.Surface | None = None
        self._outfit_cache: dict[str, tuple[pygame.Surface, pygame.Surface]] = {}
        try:
            from app.core.paths import resource_path
            from game.gfx_outfit import recolor_operator_sprite
            bg_p = resource_path("assets", "room", "room_bg.png")
            if bg_p.exists():
                self._bg_png = pygame.transform.smoothscale(pygame.image.load(str(bg_p)).convert_alpha(), (VIRTUAL_W, 720))
            ch_p = resource_path("assets", "character", "operator.png")
            if ch_p.exists():
                self._char_png = pygame.image.load(str(ch_p)).convert_alpha()
                self._char_png_flip = pygame.transform.flip(self._char_png, True, False)
                for col_k in ("green", "cyan", "amber", "purple"):
                    rec = recolor_operator_sprite(self._char_png, col_k)
                    self._outfit_cache[col_k] = (rec, pygame.transform.flip(rec, True, False))
        except Exception:
            pass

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
        if event.type == pygame.KEYDOWN and event.key == pygame.K_g:
            self.engine.sfx.play("click")
            self.engine.switch_scene("city")
            return
        if event.type == pygame.MOUSEMOTION:
            self.hover = ""
            for name, r in self.zones.items():
                if r.collidepoint(mpos):
                    self.hover = name
                    break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if pygame.Rect(VIRTUAL_W - 196, 16, 178, 36).collidepoint(mpos):
                self.engine.sfx.play("click")
                self.engine.switch_scene("city")
                return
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
        from app.core.shop import get_owned_items
        import math

        xp = int(self.engine.db.get_profile().get("xp", 0))
        owned = get_owned_items(self.engine.db)
        monitors = 3 if ("triple_monitor" in owned or xp >= 1200) else (2 if ("dual_monitor" in owned or xp >= 300) else 1)
        stickers = [a.sticker for a in list_unlocked(self.engine.db)]
        if self._bg_png is not None:
            surf.blit(self._bg_png, (0, 0))
            # Live animated rain streaks clipped strictly inside the panoramic window glass
            win_clip = pygame.Rect(216, 178, 848, 224)
            prev_clip = surf.get_clip()
            surf.set_clip(win_clip)
            for dx, dy, _spd in self._rain:
                ry = 178 + (dy % 224)
                pygame.draw.line(surf, (120, 200, 230), (int(dx), int(ry)), (int(dx) - 4, int(ry) + 14), 1)
            surf.set_clip(prev_clip)
            # Draw REAL PC setup on the desk (1, 2, or 3 monitors + stands + keyboard + mouse!)
            self._draw_pc_setup(surf, monitors)
        else:
            draw_pixel_room(surf, self._t, self._rain, self._steam, monitors=monitors, stickers=stickers, hover_zone=self.hover)

        # Subtle warm glow on coffee station (no giant orange circle!)
        if "synth_lamp" in owned:
            lg = pygame.Surface((180, 120), pygame.SRCALPHA)
            pygame.draw.ellipse(lg, (255, 178, 60, 22), (0, 0, 180, 120))
            surf.blit(lg, (935, 360))

        # Clean, recognizable cyber cat walking on the floor in front of the bed
        if "neon_cat" in owned:
            self._draw_cat(surf, int(290 + math.sin(self._t * 0.42) * 72), self.FLOOR_Y + 46)

        # Real pixel-recolored hoodie sprite (NO colored oval halo!)
        outfit_key = self.engine.db.get_setting("outfit", "green") or "green"
        pair = self._outfit_cache.get(outfit_key)
        if pair is not None:
            sp = pair[0] if self.facing >= 0 else pair[1]
            bob = int(math.sin(self._t * (9.0 if self.state == "walking" else 2.2)) * (3 if self.state == "walking" else 1))
            sh = pygame.Surface((68, 16), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (0, 0, 0, 145), sh.get_rect())
            surf.blit(sh, (int(self.char_x) - 34, self.FLOOR_Y - 5))
            surf.blit(sp, (int(self.char_x) - sp.get_width() // 2, self.FLOOR_Y - sp.get_height() + bob + 2))
        elif self._char_png is not None:
            sp = self._char_png if self.facing >= 0 else self._char_png_flip
            surf.blit(sp, (int(self.char_x) - sp.get_width() // 2, self.FLOOR_Y - sp.get_height() + 2))
        else:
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
        out_r = pygame.Rect(VIRTUAL_W - 196, 16, 178, 36)
        from game.gfx import draw_game_button
        draw_game_button(surf, out_r, "▸ Улица [G]", PALETTE["amber"], font_size=12)

    def _draw_pc_setup(self, surf: pygame.Surface, monitors: int) -> None:
        """Draw crisp 1/2/3 monitor hacker workstation sitting squarely on the desk (y=440)."""
        desk_y = 460
        cx = 684
        # PC tower under/on right side of desk
        tower = pygame.Rect(816, desk_y - 96, 48, 96)
        pygame.draw.rect(surf, (14, 19, 28), tower, border_radius=4)
        pygame.draw.rect(surf, (46, 62, 82), tower, 2, border_radius=4)
        pygame.draw.circle(surf, PALETTE["cyan"], (tower.x + 12, tower.y + 14), 3)
        pygame.draw.line(surf, PALETTE["green"], (tower.x + 10, tower.bottom - 14), (tower.right - 10, tower.bottom - 14), 2)
        # Monitor positions (centered above desk)
        if monitors == 1:
            xs = (cx,)
        elif monitors == 2:
            xs = (cx - 66, cx + 66)
        else:
            xs = (cx - 128, cx, cx + 128)
        for idx, mx in enumerate(xs):
            mw, mh = 114, 68
            # Stand base & neck
            pygame.draw.rect(surf, (22, 30, 42), (mx - 22, desk_y - 6, 44, 6), border_radius=2)
            pygame.draw.rect(surf, (28, 38, 52), (mx - 5, desk_y - 22, 10, 18))
            # Soft screen glow
            gl = pygame.Surface((mw + 30, mh + 24), pygame.SRCALPHA)
            pygame.draw.rect(gl, (0, 210, 255, 22), gl.get_rect(), border_radius=8)
            surf.blit(gl, (mx - mw // 2 - 15, desk_y - 22 - mh - 12))
            # Bezel & screen
            mr = pygame.Rect(mx - mw // 2, desk_y - 22 - mh, mw, mh)
            pygame.draw.rect(surf, (12, 16, 24), mr, border_radius=5)
            pygame.draw.rect(surf, (60, 82, 108), mr, 2, border_radius=5)
            scr = mr.inflate(-8, -8)
            pygame.draw.rect(surf, (6, 14, 22), scr, border_radius=2)
            # Live scrolling terminal code lines
            scroll = int(self._t * 2.5 + idx * 3)
            for ln in range(5):
                lw = 24 + ((scroll + ln * 17 + idx * 11) % 62)
                col = PALETTE["green"] if (ln + idx) % 2 == 0 else PALETTE["cyan"]
                pygame.draw.line(surf, col, (scr.x + 6, scr.y + 8 + ln * 10), (scr.x + 6 + lw, scr.y + 8 + ln * 10), 2)
        # Mechanical keyboard & mouse on desk
        kb = pygame.Rect(cx - 56, desk_y + 2, 112, 12)
        pygame.draw.rect(surf, (18, 24, 34), kb, border_radius=3)
        pygame.draw.line(surf, PALETTE["cyan"], (kb.x + 6, kb.centery), (kb.right - 6, kb.centery), 2)
        pygame.draw.ellipse(surf, (24, 32, 46), (cx + 70, desk_y + 2, 18, 12))
        pygame.draw.ellipse(surf, PALETTE["green"], (cx + 70, desk_y + 2, 18, 12), 1)

    def _draw_cat(self, surf: pygame.Surface, cx: int, cy: int) -> None:
        """Cute, clearly recognizable pixel-art cat sitting/walking on the floor."""
        import math
        facing = 1 if math.cos(self._t * 0.42) >= 0 else -1
        # Shadow
        sh = pygame.Surface((46, 10), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 145), sh.get_rect())
        surf.blit(sh, (cx - 23, cy - 4))
        # Wagging tail
        tx = cx - 18 * facing
        ty = cy - 18 + int(math.sin(self._t * 4.5) * 6)
        pygame.draw.line(surf, (46, 56, 72), (cx - 12 * facing, cy - 10), (tx, ty), 4)
        # Body + darker tabby stripes
        pygame.draw.ellipse(surf, (42, 52, 68), (cx - 18, cy - 22, 36, 20))
        pygame.draw.line(surf, (24, 30, 42), (cx - 6, cy - 21), (cx - 6, cy - 12), 2)
        pygame.draw.line(surf, (24, 30, 42), (cx + 2, cy - 21), (cx + 2, cy - 12), 2)
        # Paws
        pygame.draw.circle(surf, (220, 226, 234), (cx - 10, cy - 3), 4)
        pygame.draw.circle(surf, (220, 226, 234), (cx + 10, cy - 3), 4)
        # Head + pointed ears
        hx = cx + 12 * facing
        hy = cy - 24
        pygame.draw.circle(surf, (48, 58, 76), (hx, hy), 10)
        pygame.draw.polygon(surf, (48, 58, 76), [(hx - 8, hy - 6), (hx - 5, hy - 18), (hx - 1, hy - 9)])
        pygame.draw.polygon(surf, (48, 58, 76), [(hx + 1, hy - 9), (hx + 5, hy - 18), (hx + 8, hy - 6)])
        # Bright cat eyes + nose + whiskers
        pygame.draw.circle(surf, PALETTE["green"], (hx + 3 * facing, hy - 1), 2)
        pygame.draw.circle(surf, PALETTE["green"], (hx - 3 * facing, hy - 1), 2)
        pygame.draw.circle(surf, (255, 130, 150), (hx + 1 * facing, hy + 3), 2)
        pygame.draw.line(surf, (190, 200, 215), (hx + 5 * facing, hy + 3), (hx + 13 * facing, hy + 1), 1)
        pygame.draw.line(surf, (190, 200, 215), (hx + 5 * facing, hy + 4), (hx + 13 * facing, hy + 6), 1)
