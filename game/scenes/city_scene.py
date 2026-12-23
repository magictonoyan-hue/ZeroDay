"""CityScene (HD 1280x720): GTA-style free 2D roaming in Neo-District.

Controls:
  WASD / Arrows  - Free 2D walk (sidewalk, street, alley)
  Shift          - Sprint (uses regenerating Stamina)
  E              - Interact with nearest building (HOME / BARBER / 24/7 MART / ALLEY)
  F / Space / LMB - Melee punch (live combat vs KAI with lunge, sparks, knockback)
  C / RMB        - Dodge roll (short dash + i-frames)
  ESC            - Close menu / Return to RoomScene
"""
from __future__ import annotations

import math
import random
import pygame

from app.core.paths import resource_path
from game.gfx import draw_corner_ticks, draw_game_button, draw_glow_rect
from game.theme import PALETTE, VIRTUAL_H, VIRTUAL_W, get_font


class CityScene:
    # Playable 2D ground bounds (sidewalk + street asphalt)
    MIN_X, MAX_X = 48.0, VIRTUAL_W - 48.0
    MIN_Y, MAX_Y = 505.0, VIRTUAL_H - 22.0
    ROAD_Y_TOP, ROAD_Y_BOT = 588.0, 686.0

    def __init__(self, engine) -> None:
        self.engine = engine
        self._t = 0.0

        # Player state (free 2D coords = feet position)
        self.px = 160.0
        self.py = 560.0
        self.vx = 0.0
        self.vy = 0.0
        self.facing = 1
        self.walking = False
        self.sprinting = False
        self.stamina = 100.0
        self.player_hp = 100
        self.attack_cd = 0.0
        self.attack_anim = 0.0
        self.dodge_cd = 0.0
        self.dodge_anim = 0.0
        self.hit_flash = 0.0
        self.shake_t = 0.0
        self.shake_mag = 0.0

        # Live rival NPC: KAI (patrols near alley, chases & fights on street)
        self.kai_x = 1095.0
        self.kai_y = 558.0
        self.kai_facing = -1
        self.kai_hp = 100
        self.kai_alive = True
        self.kai_respawn_t = 0.0
        self.kai_aggro = False
        self.kai_atk_cd = 0.0
        self.kai_windup = 0.0
        self.kai_flash = 0.0
        self.kai_patrol_dir = -1

        # Ambient street traffic (neon cyber-cabs)
        self._cars = [
            {"x": 220.0, "y": 612.0, "spd": 260.0, "dir": 1, "col": PALETTE["cyan"], "w": 116},
            {"x": 960.0, "y": 656.0, "spd": 310.0, "dir": -1, "col": PALETTE["amber"], "w": 108},
        ]

        # Weather & floating combat/reward text
        self._rain = [[random.uniform(0, VIRTUAL_W), random.uniform(0, VIRTUAL_H), random.uniform(260, 390)] for _ in range(95)]
        self._popups: list[dict] = []  # {"x","y","txt","col","life"}

        # Feedback / interaction state
        self._mpos = (0, 0)
        self.bubble = ""
        self.bubble_t = 0.0
        self.modal = ""  # "" | "barber" | "mart"
        self.near_zone = ""

        # Optional painted character sprite
        self._char_png = None
        self._char_flip = None
        try:
            cp = resource_path("assets", "character", "operator.png")
            if cp.exists():
                self._char_png = pygame.image.load(str(cp)).convert_alpha()
                self._char_flip = pygame.transform.flip(self._char_png, True, False)
        except Exception:
            pass

        # 4 interactive buildings along the top sidewalk
        self.zones = {
            "home": pygame.Rect(40, 265, 220, 260),
            "barber": pygame.Rect(330, 285, 250, 240),
            "mart": pygame.Rect(650, 275, 260, 250),
            "alley": pygame.Rect(980, 295, 250, 230),
        }

    def on_enter(self) -> None:
        self.modal = ""
        self.player_hp = int(self.engine.db.get_setting("player_hp", "100") or 100)
        self.stamina = 100.0
        self.px, self.py = 160.0, 560.0
        self.kai_aggro = False
        self.kai_windup = 0.0
        if not self.kai_alive and self.kai_respawn_t <= 0:
            self.kai_alive = True
            self.kai_hp = 100
            self.kai_x, self.kai_y = 1095.0, 558.0
        self._say("WASD ходить · Shift бег · E вход · F/Space удар · C уклон!", 4.5)

    def _say(self, text: str, dur: float = 3.0) -> None:
        self.bubble = text
        self.bubble_t = dur

    def _popup(self, x: float, y: float, txt: str, col: tuple[int, int, int]) -> None:
        self._popups.append({"x": x, "y": y, "txt": txt, "col": col, "life": 0.95})

    def _shake(self, mag: float = 6.0, dur: float = 0.16) -> None:
        self.shake_mag = max(self.shake_mag, mag)
        self.shake_t = max(self.shake_t, dur)

    def _player_punch(self) -> None:
        if self.attack_cd > 0 or self.dodge_anim > 0:
            return
        self.attack_cd = 0.34
        self.attack_anim = 0.18
        # Short forward lunge
        self.px = max(self.MIN_X, min(self.MAX_X, self.px + self.facing * 20))
        self.engine.sfx.play("click")

        if not self.kai_alive:
            return
        dx = self.kai_x - self.px
        dy = self.kai_y - self.py
        if abs(dx) < 92 and abs(dy) < 54 and (dx * self.facing >= -22):
            dmg = random.randint(20, 32)
            self.kai_hp = max(0, self.kai_hp - dmg)
            self.kai_flash = 0.16
            self.kai_aggro = True
            self.kai_windup = 0.0
            # Knockback
            push = 32 if dx >= 0 else -32
            self.kai_x = max(self.MIN_X + 20, min(self.MAX_X - 20, self.kai_x + push))
            self._shake(7.0, 0.15)
            self.engine.spawn_sparks(self.kai_x, self.kai_y - 78, PALETTE["amber"], 14)
            self._popup(self.kai_x, self.kai_y - 118, f"-{dmg}", PALETTE["amber"])
            self.engine.sfx.play("error")
            if self.kai_hp <= 0:
                self._kai_defeated()

    def _player_dodge(self) -> None:
        if self.dodge_cd > 0 or self.stamina < 18:
            return
        self.dodge_cd = 0.65
        self.dodge_anim = 0.22
        self.stamina = max(0.0, self.stamina - 18.0)
        self.px = max(self.MIN_X, min(self.MAX_X, self.px + self.facing * 72))
        self.engine.spawn_sparks(self.px, self.py - 20, PALETTE["cyan"], 8)
        self._popup(self.px, self.py - 102, "DODGE", PALETTE["cyan"])
        self.engine.sfx.play("click")

    def _kai_defeated(self) -> None:
        self.kai_alive = False
        self.kai_aggro = False
        self.kai_respawn_t = 18.0
        self.engine.db.add_credits(120)
        self.engine.db.set_setting("player_hp", str(self.player_hp))
        needs = self.engine.db.get_needs()
        needs["mood"] = min(100.0, needs.get("mood", 70.0) + 15.0)
        self.engine.db.save_needs(**needs)
        self.engine.sfx.play("level_up")
        self.engine.spawn_sparks(self.kai_x, self.kai_y - 60, PALETTE["amber"], 28)
        self._popup(self.kai_x, self.kai_y - 135, "+120 CR", PALETTE["green"])
        self._say("KAI повержен! +120 CR и +15 Mood!", 3.8)

    def _player_knocked_out(self) -> None:
        self.modal = ""
        self.player_hp = 35
        self.engine.db.set_setting("player_hp", "35")
        self.engine.db.set_setting("rival_revenge", "1")
        self.engine.sfx.play("alarm")
        self._shake(12.0, 0.35)
        self._say("Тебя побили! Домой -> ATX-OS -> 'netscan' и найди rival.lab (10.10.0.55)!", 5.0)
        self.engine.switch_scene("room")

    def _damage_player(self, dmg: int, label: str = "") -> None:
        if self.dodge_anim > 0:
            self._popup(self.px, self.py - 122, "EVADED!", PALETTE["cyan"])
            return
        self.player_hp = max(0, self.player_hp - dmg)
        self.hit_flash = 0.22
        self._shake(8.0, 0.18)
        self.engine.spawn_sparks(self.px, self.py - 70, PALETTE["red"], 12)
        self._popup(self.px, self.py - 118, f"-{dmg} {label}".strip(), PALETTE["red"])
        self.engine.sfx.play("error")
        if self.player_hp <= 0:
            self._player_knocked_out()

    def _enter_zone(self, name: str) -> None:
        self.engine.sfx.play("click")
        if name == "home":
            self.engine.db.set_setting("player_hp", str(self.player_hp))
            self.engine.switch_scene("room")
        elif name == "barber":
            self.modal = "barber"
        elif name == "mart":
            self.modal = "mart"
        elif name == "alley":
            if self.kai_alive:
                self.kai_aggro = True
                self._say("KAI: 'Не туда зашёл!' Бей [F/Space] или уклоняйся [C]!", 3.2)
                self.engine.sfx.play("alarm")
            else:
                self._say("В переулке тихо. KAI скоро вернётся...", 2.5)

    def handle_event(self, event: pygame.event.Event, mpos: tuple[int, int]) -> None:
        self._mpos = mpos
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.modal:
                    self.modal = ""
                else:
                    self.engine.db.set_setting("player_hp", str(self.player_hp))
                    self.engine.switch_scene("room")
                return
            if self.modal:
                return
            if event.key == pygame.K_e and self.near_zone:
                self._enter_zone(self.near_zone)
            elif event.key in (pygame.K_f, pygame.K_SPACE):
                self._player_punch()
            elif event.key == pygame.K_c:
                self._player_dodge()
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.modal:
                if event.button == 1:
                    self._handle_modal_click(mpos)
                return
            if event.button == 1:
                self.facing = 1 if mpos[0] >= self.px else -1
                self._player_punch()
            elif event.button == 3:
                self.facing = 1 if mpos[0] >= self.px else -1
                self._player_dodge()

    def _handle_modal_click(self, mpos: tuple[int, int]) -> None:
        card = pygame.Rect(VIRTUAL_W // 2 - 240, 200, 480, 290)
        if pygame.Rect(card.right - 36, card.y + 10, 26, 26).collidepoint(mpos):
            self.modal = ""
            return
        if self.modal == "barber":
            styles = [("Neon Fade (cyan)", "cyan", 80), ("Gold Buzz (amber)", "amber", 80), ("Cyber Violet (purple)", "purple", 80)]
            for i, (lbl, col, cost) in enumerate(styles):
                br = pygame.Rect(card.x + 28, card.y + 82 + i * 58, card.w - 56, 44)
                if br.collidepoint(mpos):
                    cr = int(self.engine.db.get_room_state().get("credits", 0))
                    if cr < cost:
                        self._say(f"Нужно {cost} CR (у тебя {cr} CR)!")
                        self.engine.sfx.play("error")
                    else:
                        self.engine.db.set_credits(cr - cost)
                        self.engine.db.set_setting("outfit", col)
                        self.engine.db.set_setting("hairstyle", lbl)
                        needs = self.engine.db.get_needs()
                        needs["mood"] = min(100.0, needs.get("mood", 70.0) + 20.0)
                        self.engine.db.save_needs(**needs)
                        self.engine.sfx.play("level_up")
                        self._popup(self.px, self.py - 120, "+20 MOOD", PALETTE["purple"])
                        self._say(f"Новый стиль: {lbl}!")
                        self.modal = ""
                    return
        elif self.modal == "mart":
            items = [("Энергетик (+40 EN)", "en", 50), ("Холодный кофе (+35 FC)", "fc", 45), ("Аптечка (+100 HP)", "hp", 70)]
            for i, (lbl, kind, cost) in enumerate(items):
                br = pygame.Rect(card.x + 28, card.y + 82 + i * 58, card.w - 56, 44)
                if br.collidepoint(mpos):
                    cr = int(self.engine.db.get_room_state().get("credits", 0))
                    if cr < cost:
                        self._say(f"Нужно {cost} CR (у тебя {cr} CR)!")
                        self.engine.sfx.play("error")
                    else:
                        self.engine.db.set_credits(cr - cost)
                        needs = self.engine.db.get_needs()
                        if kind == "en":
                            needs["energy"] = min(100.0, needs.get("energy", 80.0) + 40.0)
                        elif kind == "fc":
                            needs["focus"] = min(100.0, needs.get("focus", 80.0) + 35.0)
                        elif kind == "hp":
                            self.player_hp = 100
                            self.engine.db.set_setting("player_hp", "100")
                        self.engine.db.save_needs(**needs)
                        self.engine.sfx.play("coffee")
                        self._popup(self.px, self.py - 120, lbl.split()[0], PALETTE["green"])
                        self._say(f"Куплено: {lbl}!")
                    return

    def update(self, dt: float) -> None:
        self._t += dt

        # Cooldowns & flashes
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.attack_anim = max(0.0, self.attack_anim - dt)
        self.dodge_cd = max(0.0, self.dodge_cd - dt)
        self.dodge_anim = max(0.0, self.dodge_anim - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        self.kai_flash = max(0.0, self.kai_flash - dt)
        if self.shake_t > 0:
            self.shake_t = max(0.0, self.shake_t - dt)
            if self.shake_t <= 0:
                self.shake_mag = 0.0
        if self.bubble_t > 0:
            self.bubble_t -= dt
            if self.bubble_t <= 0:
                self.bubble = ""

        # Rain & popups
        for d in self._rain:
            d[1] += d[2] * dt
            d[0] -= 52 * dt
            if d[1] > VIRTUAL_H or d[0] < 0:
                d[0] = random.uniform(0, VIRTUAL_W + 60)
                d[1] = -10
        alive_pop = []
        for p in self._popups:
            p["y"] -= 44 * dt
            p["life"] -= dt
            if p["life"] > 0:
                alive_pop.append(p)
        self._popups = alive_pop

        # Ambient street traffic
        for car in self._cars:
            car["x"] += car["spd"] * car["dir"] * dt
            if car["dir"] > 0 and car["x"] > VIRTUAL_W + 140:
                car["x"] = -car["w"] - 40
            elif car["dir"] < 0 and car["x"] < -car["w"] - 140:
                car["x"] = VIRTUAL_W + 40
            # Light bump if player stands directly in front of a car
            if not self.modal and self.hit_flash <= 0 and self.dodge_anim <= 0:
                if abs(self.py - (car["y"] + 22)) < 20 and car["x"] - 10 < self.px < car["x"] + car["w"] + 10:
                    self.py = self.ROAD_Y_TOP - 24 if self.py < car["y"] + 22 else self.ROAD_Y_BOT + 18
                    self._damage_player(12, "HIT!")

        # Player free 2D movement
        if not self.modal:
            keys = pygame.key.get_pressed()
            mx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
            my = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
            moving = mx != 0 or my != 0
            want_sprint = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) and moving and self.stamina > 2
            self.sprinting = want_sprint
            if want_sprint:
                self.stamina = max(0.0, self.stamina - 28.0 * dt)
            else:
                self.stamina = min(100.0, self.stamina + 20.0 * dt)

            spd = 340.0 if want_sprint else 215.0
            if moving:
                mag = math.hypot(mx, my)
                self.px = max(self.MIN_X, min(self.MAX_X, self.px + (mx / mag) * spd * dt))
                self.py = max(self.MIN_Y, min(self.MAX_Y, self.py + (my / mag) * (spd * 0.72) * dt))
                if mx != 0:
                    self.facing = 1 if mx > 0 else -1
                self.walking = True
            else:
                self.walking = False

        # Nearest interactive zone (when player stands near storefront)
        self.near_zone = ""
        if self.py < 582:
            best_d = 9999.0
            for key, r in self.zones.items():
                d = abs(self.px - r.centerx)
                if d < r.w * 0.56 and d < best_d:
                    best_d = d
                    self.near_zone = key

        # KAI AI (patrol -> aggro -> telegraph -> punch)
        if not self.kai_alive:
            self.kai_respawn_t -= dt
            if self.kai_respawn_t <= 0:
                self.kai_alive = True
                self.kai_hp = 100
                self.kai_x, self.kai_y = 1095.0, 558.0
                self.kai_aggro = False
        else:
            self.kai_atk_cd = max(0.0, self.kai_atk_cd - dt)
            dist = math.hypot(self.px - self.kai_x, self.py - self.kai_y)
            if dist < 145 and not self.modal:
                self.kai_aggro = True
            if self.kai_aggro and not self.modal:
                if dist > 62:
                    dx = self.px - self.kai_x
                    dy = self.py - self.kai_y
                    m = max(1.0, math.hypot(dx, dy))
                    self.kai_x = max(self.MIN_X, min(self.MAX_X, self.kai_x + (dx / m) * 142 * dt))
                    self.kai_y = max(self.MIN_Y, min(self.MAX_Y, self.kai_y + (dy / m) * 102 * dt))
                    self.kai_facing = 1 if dx >= 0 else -1
                elif self.kai_atk_cd <= 0 and self.kai_windup <= 0:
                    self.kai_windup = 0.34  # clear visual telegraph!
                if self.kai_windup > 0:
                    self.kai_windup -= dt
                    if self.kai_windup <= 0:
                        self.kai_atk_cd = 1.15
                        if math.hypot(self.px - self.kai_x, self.py - self.kai_y) < 82:
                            self._damage_player(random.randint(14, 22))
            else:
                # Calm alley patrol
                self.kai_x += self.kai_patrol_dir * 42 * dt
                self.kai_facing = self.kai_patrol_dir
                if self.kai_x < 1015:
                    self.kai_patrol_dir = 1
                elif self.kai_x > 1185:
                    self.kai_patrol_dir = -1

    def draw(self, surf: pygame.Surface) -> None:
        # Render to temp surface if screen shaking
        sx = int(random.uniform(-self.shake_mag, self.shake_mag)) if self.shake_t > 0 else 0
        sy = int(random.uniform(-self.shake_mag, self.shake_mag)) if self.shake_t > 0 else 0
        target = pygame.Surface((VIRTUAL_W, VIRTUAL_H)) if (sx or sy) else surf

        # Night sky gradient
        for y in range(VIRTUAL_H):
            t = y / VIRTUAL_H
            col = (int(6 + 10 * t), int(9 + 14 * t), int(18 + 20 * t))
            pygame.draw.line(target, col, (0, y), (VIRTUAL_W, y))

        # Distant skyline silhouettes
        for i, (bx, bw, bh) in enumerate(((20, 120, 260), (160, 90, 320), (280, 140, 230), (470, 110, 350), (620, 150, 290), (830, 120, 340), (1010, 140, 260), (1160, 110, 310))):
            pygame.draw.rect(target, (11, 17, 28), (bx, 525 - bh, bw, bh))
            for wy in range(525 - bh + 22, 410, 28):
                for wx in range(bx + 14, bx + bw - 14, 24):
                    if (wx + wy + i) % 3 == 0:
                        pygame.draw.rect(target, (0, 180, 210) if (wx + i) % 2 == 0 else (255, 170, 40), (wx, wy, 7, 10))

        # Upper sidewalk
        pygame.draw.rect(target, (18, 24, 34), (0, 505, VIRTUAL_W, 83))
        pygame.draw.line(target, PALETTE["border_hi"], (0, 588), (VIRTUAL_W, 588), 2)

        # Asphalt road + dashed lane + lower curb
        pygame.draw.rect(target, (9, 13, 20), (0, 588, VIRTUAL_W, 98))
        for lx in range(0, VIRTUAL_W, 88):
            pygame.draw.rect(target, (72, 82, 98), (lx + 10, 634, 46, 4), border_radius=2)
        pygame.draw.rect(target, (16, 22, 32), (0, 686, VIRTUAL_W, VIRTUAL_H - 686))
        pygame.draw.line(target, PALETTE["border_hi"], (0, 686), (VIRTUAL_W, 686), 2)

        # 4 interactive buildings with facades
        specs = [
            ("home", "HOME", "Домой к ПК", PALETTE["green"]),
            ("barber", "BARBER", "Стрижка · 80 CR", PALETTE["purple"]),
            ("mart", "24/7 MART", "Еда / Аптечка", PALETTE["amber"]),
            ("alley", "ALLEY", "Переулок KAI", PALETTE["red"]),
        ]
        for key, sign, sub, col in specs:
            r = self.zones[key]
            hov = self.near_zone == key
            if hov:
                draw_glow_rect(target, r, col, radius=10, layers=3, spread=4, max_alpha=36)
            pygame.draw.rect(target, (14, 20, 31), r, border_top_left_radius=8, border_top_right_radius=8)
            pygame.draw.rect(target, col if hov else PALETTE["border_hi"], r, 2 if hov else 1, border_top_left_radius=8, border_top_right_radius=8)
            sr = pygame.Rect(r.x + 22, r.y + 18, r.w - 44, 40)
            draw_glow_rect(target, sr, col, radius=6, layers=2, spread=3, max_alpha=36)
            pygame.draw.rect(target, (10, 16, 26), sr, border_radius=6)
            pygame.draw.rect(target, col, sr, 2, border_radius=6)
            st = get_font(18, bold=True).render(sign, True, col)
            target.blit(st, st.get_rect(center=sr.center))
            if key in ("home", "barber", "mart"):
                awning = pygame.Rect(r.x + 12, r.y + 70, r.w - 24, 12)
                pygame.draw.rect(target, (18, 26, 38), awning, border_radius=3)
                pygame.draw.line(target, col, (awning.x, awning.bottom), (awning.right, awning.bottom), 2)
                win_r = pygame.Rect(r.x + 22, r.y + 96, r.w - 102, 74)
                pygame.draw.rect(target, (18, 28, 42), win_r, border_radius=4)
                pygame.draw.rect(target, col, win_r, 1, border_radius=4)
                if key == "barber":
                    pole = pygame.Rect(r.right - 26, r.y + 98, 10, 50)
                    pygame.draw.rect(target, (238, 240, 248), pole, border_radius=4)
                    for py_i in range(pole.y + 4, pole.bottom - 4, 10):
                        pygame.draw.line(target, PALETTE["red"] if (py_i // 10) % 2 == 0 else PALETTE["cyan"], (pole.x + 1, py_i), (pole.right - 1, py_i + 4), 3)
                door = pygame.Rect(r.right - 66, r.bottom - 108, 44, 108)
                pygame.draw.rect(target, (8, 13, 21), door, border_top_left_radius=4, border_top_right_radius=4)
                pygame.draw.rect(target, col, door, 1, border_top_left_radius=4, border_top_right_radius=4)
                pygame.draw.circle(target, PALETTE["amber"], (door.x + 9, door.centery + 8), 3)
            else:
                arch = pygame.Rect(r.x + 34, r.y + 76, r.w - 68, r.bottom - (r.y + 76))
                pygame.draw.rect(target, (5, 7, 12), arch, border_top_left_radius=18, border_top_right_radius=18)
                pygame.draw.rect(target, (44, 16, 26), arch, 1, border_top_left_radius=18, border_top_right_radius=18)
            refl = pygame.Surface((r.w - 20, 26), pygame.SRCALPHA)
            pygame.draw.ellipse(refl, (*col, 22), refl.get_rect())
            target.blit(refl, (r.x + 10, 592))
            if hov:
                tag = f"[E] {sub}"
                tt = get_font(12, bold=True).render(tag, True, col)
                pr = tt.get_rect(center=(r.centerx, r.y - 16)).inflate(16, 8)
                pygame.draw.rect(target, (10, 16, 26), pr, border_radius=6)
                pygame.draw.rect(target, col, pr, 1, border_radius=6)
                target.blit(tt, tt.get_rect(center=pr.center))

        # Depth-sort actors & cars by Y
        drawables: list[tuple[float, callable]] = []
        for car in self._cars:
            drawables.append((car["y"] + 26, lambda c=car: self._draw_car(target, c)))
        if self.kai_alive:
            drawables.append((self.kai_y, lambda: self._draw_kai(target)))
        drawables.append((self.py, lambda: self._draw_player(target)))
        drawables.sort(key=lambda item: item[0])
        for _, fn in drawables:
            fn()

        # Rain streaks
        for dx, dy, _spd in self._rain:
            pygame.draw.line(target, (110, 185, 220), (int(dx), int(dy)), (int(dx) - 4, int(dy) + 14), 1)

        # Floating damage / reward popups
        fp = get_font(14, bold=True)
        for p in self._popups:
            pt = fp.render(p["txt"], True, p["col"])
            target.blit(pt, pt.get_rect(center=(int(p["x"]), int(p["y"]))))

        # Top-left HUD: HP, Stamina, CR
        cr = int(self.engine.db.get_room_state().get("credits", 0))
        hud = pygame.Rect(18, 16, 290, 68)
        pygame.draw.rect(target, (10, 15, 24), hud, border_radius=8)
        pygame.draw.rect(target, PALETTE["border_hi"], hud, 1, border_radius=8)
        f11 = get_font(11, bold=True)
        hp_col = PALETTE["red"] if self.player_hp < 40 else PALETTE["green"]
        target.blit(f11.render("HP", True, hp_col), (30, 25))
        pygame.draw.rect(target, (22, 32, 46), (56, 27, 134, 9), border_radius=4)
        pygame.draw.rect(target, hp_col, (56, 27, int(134 * self.player_hp / 100), 9), border_radius=4)
        target.blit(f11.render("ST", True, PALETTE["cyan"]), (30, 45))
        pygame.draw.rect(target, (22, 32, 46), (56, 47, 134, 9), border_radius=4)
        pygame.draw.rect(target, PALETTE["cyan"], (56, 47, int(134 * self.stamina / 100), 9), border_radius=4)
        target.blit(get_font(12, bold=True).render(f"{cr} CR", True, PALETTE["amber"]), (206, 26))
        target.blit(f11.render("NEO-DISTRICT", True, PALETTE["muted"]), (204, 46))

        # Top-right GTA-style Minimap
        mm = pygame.Rect(VIRTUAL_W - 216, 16, 198, 68)
        pygame.draw.rect(target, (8, 13, 22), mm, border_radius=8)
        pygame.draw.rect(target, PALETTE["cyan"], mm, 1, border_radius=8)
        for key, _s, _sub, col in specs:
            zr = self.zones[key]
            mx = mm.x + int(zr.centerx / VIRTUAL_W * mm.w)
            pygame.draw.rect(target, col, (mx - 6, mm.y + 12, 12, 10), border_radius=2)
        pygame.draw.line(target, (52, 64, 80), (mm.x + 6, mm.y + 42), (mm.right - 6, mm.y + 42), 8)
        if self.kai_alive:
            kx_m = mm.x + int(self.kai_x / VIRTUAL_W * mm.w)
            ky_m = mm.y + 24 + int((self.kai_y - self.MIN_Y) / max(1, self.MAX_Y - self.MIN_Y) * 34)
            pygame.draw.circle(target, PALETTE["red"], (kx_m, ky_m), 4)
        px_m = mm.x + int(self.px / VIRTUAL_W * mm.w)
        py_m = mm.y + 24 + int((self.py - self.MIN_Y) / max(1, self.MAX_Y - self.MIN_Y) * 34)
        pygame.draw.circle(target, PALETTE["green"], (px_m, py_m), 4)

        # Bubble / controls hint bar
        if self.bubble:
            f = get_font(12, bold=True)
            bw = min(760, f.size(self.bubble)[0] + 28)
            bx = VIRTUAL_W // 2 - bw // 2
            pygame.draw.rect(target, (10, 16, 26), (bx, 20, bw, 32), border_radius=8)
            pygame.draw.rect(target, PALETTE["cyan"], (bx, 20, bw, 32), 1, border_radius=8)
            target.blit(f.render(self.bubble, True, PALETTE["text"]), (bx + 14, 28))

        if self.modal:
            self._draw_modal(target)

        if sx or sy:
            surf.fill((0, 0, 0))
            surf.blit(target, (sx, sy))

    def _draw_car(self, surf: pygame.Surface, car: dict) -> None:
        r = pygame.Rect(int(car["x"]), int(car["y"]), car["w"], 34)
        pygame.draw.rect(surf, (14, 20, 32), r, border_radius=8)
        pygame.draw.rect(surf, car["col"], r, 2, border_radius=8)
        # Windshield
        cab = pygame.Rect(r.x + 24, r.y - 12, r.w - 48, 16)
        pygame.draw.rect(surf, (22, 34, 52), cab, border_top_left_radius=6, border_top_right_radius=6)
        pygame.draw.rect(surf, car["col"], cab, 1, border_top_left_radius=6, border_top_right_radius=6)
        # Headlight beam
        hx = r.right if car["dir"] > 0 else r.x
        beam = pygame.Surface((70, 26), pygame.SRCALPHA)
        pygame.draw.polygon(beam, (*car["col"], 36), [(0, 6), (70, 0), (70, 26), (0, 20)] if car["dir"] > 0 else [(70, 6), (0, 0), (0, 26), (70, 20)])
        surf.blit(beam, (hx if car["dir"] > 0 else hx - 70, r.y + 4))

    def _draw_kai(self, surf: pygame.Surface) -> None:
        kx, ky = int(self.kai_x), int(self.kai_y)
        sh = pygame.Surface((58, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 130), sh.get_rect())
        surf.blit(sh, (kx - 29, ky - 7))
        col = (255, 220, 220) if self.kai_flash > 0 else (28, 14, 24)
        rim = PALETTE["amber"] if self.kai_windup > 0 else PALETTE["red"]
        pygame.draw.ellipse(surf, col, (kx - 14, ky - 118, 28, 30))
        pygame.draw.rect(surf, col, (kx - 19, ky - 88, 38, 56), border_radius=6)
        pygame.draw.rect(surf, rim, (kx - 19, ky - 88, 38, 56), 2, border_radius=6)
        pygame.draw.rect(surf, (16, 10, 20), (kx - 14, ky - 34, 11, 34))
        pygame.draw.rect(surf, (16, 10, 20), (kx + 3, ky - 34, 11, 34))
        ex = kx + (5 if self.kai_facing > 0 else -7)
        pygame.draw.circle(surf, rim, (ex, ky - 104), 3)
        # Mini HP bar above KAI
        bw = 54
        pygame.draw.rect(surf, (20, 12, 18), (kx - bw // 2, ky - 132, bw, 6), border_radius=3)
        pygame.draw.rect(surf, PALETTE["red"], (kx - bw // 2, ky - 132, int(bw * self.kai_hp / 100), 6), border_radius=3)
        if self.kai_windup > 0:
            wt = get_font(12, bold=True).render("!", True, PALETTE["amber"])
            surf.blit(wt, wt.get_rect(center=(kx, ky - 146)))

    def _draw_player(self, surf: pygame.Surface) -> None:
        px, py = int(self.px), int(self.py)
        sh = pygame.Surface((72, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 130), sh.get_rect())
        surf.blit(sh, (px - 36, py - 8))
        bob = int(math.sin(self._t * (13.0 if self.sprinting else 9.0 if self.walking else 2.2)) * (5 if self.sprinting else 3 if self.walking else 2))
        if self._char_png is not None:
            sp = self._char_png if self.facing >= 0 else self._char_flip
            if self.dodge_anim > 0:
                sp = sp.copy()
                sp.set_alpha(150)
            surf.blit(sp, (px - sp.get_width() // 2, py - sp.get_height() + bob + 6))
        if self.hit_flash > 0:
            fl = pygame.Surface((56, 150), pygame.SRCALPHA)
            fl.fill((255, 50, 90, 90))
            surf.blit(fl, (px - 28, py - 150))
        if self.attack_anim > 0:
            # Punch arc flash
            ax = px + self.facing * 42
            ay = py - 82
            pygame.draw.circle(surf, PALETTE["amber"], (ax, ay), 14, 2)
            pygame.draw.line(surf, PALETTE["green"], (px + self.facing * 12, ay), (ax + self.facing * 10, ay), 3)

    def _draw_modal(self, surf: pygame.Surface) -> None:
        mpos = self._mpos
        dim = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 155))
        surf.blit(dim, (0, 0))
        card = pygame.Rect(VIRTUAL_W // 2 - 240, 200, 480, 290)
        draw_glow_rect(surf, card, PALETTE["cyan"], radius=12, layers=3, spread=4, max_alpha=34)
        pygame.draw.rect(surf, (11, 16, 25), card, border_radius=12)
        pygame.draw.rect(surf, PALETTE["cyan"], card, 1, border_radius=12)
        draw_corner_ticks(surf, card, PALETTE["green"], length=12, thickness=2, pad=4)
        close_r = pygame.Rect(card.right - 36, card.y + 10, 26, 26)
        draw_game_button(surf, close_r, "×", PALETTE["red"], hovered=close_r.collidepoint(mpos), font_size=13)

        if self.modal == "barber":
            surf.blit(get_font(18, bold=True).render("NEON FADE · BARBERSHOP", True, PALETTE["purple"]), (card.x + 28, card.y + 24))
            for i, (lbl, col) in enumerate((("Neon Fade (cyan) · 80 CR", PALETTE["cyan"]), ("Gold Buzz (amber) · 80 CR", PALETTE["amber"]), ("Cyber Violet (purple) · 80 CR", PALETTE["purple"]))):
                br = pygame.Rect(card.x + 28, card.y + 82 + i * 58, card.w - 56, 44)
                draw_game_button(surf, br, lbl, col, hovered=br.collidepoint(mpos), font_size=13)
        elif self.modal == "mart":
            surf.blit(get_font(18, bold=True).render("24/7 CYBER MART", True, PALETTE["amber"]), (card.x + 28, card.y + 24))
            for i, (lbl, col) in enumerate((("Энергетик (+40 EN) · 50 CR", PALETTE["green"]), ("Холодный кофе (+35 FC) · 45 CR", PALETTE["cyan"]), ("Аптечка (+100 HP) · 70 CR", PALETTE["red"]))):
                br = pygame.Rect(card.x + 28, card.y + 82 + i * 58, card.w - 56, 44)
                draw_game_button(surf, br, lbl, col, hovered=br.collidepoint(mpos), font_size=13)
