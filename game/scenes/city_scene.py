"""CityScene (HD 1280x720): 3 interconnected cyberpunk districts with GTA-style control, NPCs & street missions.

Districts (walk past left/right edge to travel seamlessly!):
  0: NEON ROW     (HOME, BARBER, 24/7 MART, ALLEY)  - KIRA, MARA, TOKO, GHOST, KAI
  1: CYBER PLAZA  (ARCADE, CAFE 0x, METRO, CLINIC)  - PULSE, ZERO_DOC, BYTE
  2: BLACK DOCKS  (WAREHOUSE, CRANE, SHED, PIER)    - CAP, VEXER (tougher rival)

Controls:
  WASD / Arrows   - Free 2D movement with inertia
  Shift           - Sprint (regenerating Stamina)
  E               - Talk to nearest NPC / enter building / pick up data case
  F / Space / LMB - Melee punch (live combat vs KAI / VEXER)
  C / RMB         - Dodge roll (dash + i-frames)
  ESC             - Close menu/dialog or return to RoomScene
"""
from __future__ import annotations

import math
import random
import pygame

from app.core.paths import resource_path
from game.gfx import draw_corner_ticks, draw_game_button, draw_glow_rect
from game.theme import PALETTE, VIRTUAL_H, VIRTUAL_W, get_font


DISTRICT_NAMES = ("NEON ROW", "CYBER PLAZA", "BLACK DOCKS")
DISTRICT_ZONES = [
    [
        ("home", "HOME", "Домой к ПК", PALETTE["green"], pygame.Rect(40, 265, 220, 260)),
        ("barber", "BARBER", "Стрижка · 80 CR", PALETTE["purple"], pygame.Rect(330, 285, 250, 240)),
        ("mart", "24/7 MART", "Еда / Аптечка", PALETTE["amber"], pygame.Rect(650, 275, 260, 250)),
        ("alley", "ALLEY", "Переулок KAI", PALETTE["red"], pygame.Rect(980, 295, 250, 230)),
    ],
    [
        ("arcade", "ARCADE", "Неон-клуб", PALETTE["purple"], pygame.Rect(50, 275, 240, 250)),
        ("cafe", "CAFE 0x", "Кофе / Дропы", PALETTE["cyan"], pygame.Rect(350, 270, 260, 255)),
        ("metro", "METRO", "Станция DOCKS", PALETTE["amber"], pygame.Rect(680, 285, 230, 240)),
        ("clinic", "CLINIC", "Лечение · 45 CR", PALETTE["green"], pygame.Rect(970, 275, 250, 250)),
    ],
    [
        ("warehouse", "WAREHOUSE", "Склад №7", PALETTE["cyan"], pygame.Rect(50, 260, 260, 265)),
        ("crane", "CRANE BAY", "Портовый кран", PALETTE["amber"], pygame.Rect(370, 250, 250, 275)),
        ("shed", "DATA SHED", "Тайник сети", PALETTE["purple"], pygame.Rect(680, 295, 240, 230)),
        ("pier", "PIER 09", "Охрана VEXER", PALETTE["red"], pygame.Rect(980, 275, 250, 250)),
    ],
]

DISTRICT_NPCS = [
    [
        {"id": "kira", "name": "KIRA", "role": "SOC-аналитик", "x": 270.0, "y": 548.0, "base_x": 270.0, "patrol": 36.0, "spd": 26.0, "dir": 1, "col": PALETTE["cyan"], "hair": (40, 210, 255), "coat": (18, 42, 62)},
        {"id": "mara", "name": "MARA", "role": "Барбер", "x": 470.0, "y": 532.0, "base_x": 470.0, "patrol": 0.0, "spd": 0.0, "dir": -1, "col": PALETTE["purple"], "hair": (210, 90, 255), "coat": (44, 20, 56)},
        {"id": "toko", "name": "TOKO", "role": "Продавец 24/7", "x": 792.0, "y": 532.0, "base_x": 792.0, "patrol": 0.0, "spd": 0.0, "dir": -1, "col": PALETTE["amber"], "hair": (255, 198, 70), "coat": (52, 38, 16)},
        {"id": "ghost", "name": "GHOST", "role": "Информатор", "x": 932.0, "y": 546.0, "base_x": 932.0, "patrol": 14.0, "spd": 18.0, "dir": -1, "col": PALETTE["green"], "hair": (200, 220, 230), "coat": (16, 36, 34)},
    ],
    [
        {"id": "pulse", "name": "PULSE", "role": "Бариста / DJ", "x": 480.0, "y": 538.0, "base_x": 480.0, "patrol": 22.0, "spd": 20.0, "dir": 1, "col": PALETTE["cyan"], "hair": (0, 245, 155), "coat": (22, 36, 58)},
        {"id": "byte", "name": "BYTE", "role": "Охрана метро", "x": 796.0, "y": 542.0, "base_x": 796.0, "patrol": 18.0, "spd": 16.0, "dir": -1, "col": PALETTE["amber"], "hair": (255, 170, 50), "coat": (46, 36, 20)},
        {"id": "zero_doc", "name": "ZERO_DOC", "role": "Кибер-доктор", "x": 1095.0, "y": 536.0, "base_x": 1095.0, "patrol": 0.0, "spd": 0.0, "dir": -1, "col": PALETTE["green"], "hair": (220, 230, 240), "coat": (16, 48, 38)},
    ],
    [
        {"id": "cap", "name": "CAP", "role": "Механик порта", "x": 200.0, "y": 540.0, "base_x": 200.0, "patrol": 28.0, "spd": 22.0, "dir": 1, "col": PALETTE["amber"], "hair": (180, 190, 200), "coat": (40, 32, 22)},
    ],
]

# One collectible data-case per district for the "Утраченный дроп" street quest
DATA_CASES = [
    {"id": "drop_0", "district": 0, "x": 602.0, "y": 562.0},
    {"id": "drop_1", "district": 1, "x": 318.0, "y": 562.0},
    {"id": "drop_2", "district": 2, "x": 800.0, "y": 562.0},
]


class CityScene:
    MIN_X, MAX_X = 36.0, VIRTUAL_W - 36.0
    MIN_Y, MAX_Y = 505.0, VIRTUAL_H - 22.0
    ROAD_Y_TOP, ROAD_Y_BOT = 588.0, 686.0

    def __init__(self, engine) -> None:
        self.engine = engine
        self._t = 0.0
        self.district = 0  # 0=NEON ROW, 1=CYBER PLAZA, 2=BLACK DOCKS

        # Player state (inertia + sprint + combat)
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

        # Active NPCs/enemies per district (deep copies for patrol state)
        self._npcs_by_d = [[dict(n) for n in grp] for grp in DISTRICT_NPCS]
        self._enemies = {
            0: {"name": "KAI", "x": 1110.0, "y": 556.0, "home_x": 1110.0, "facing": -1, "hp": 100, "max_hp": 100, "alive": True, "respawn": 0.0, "aggro": False, "cd": 0.0, "windup": 0.0, "flash": 0.0, "pdir": -1, "dmg": (14, 22), "reward": 120, "col": PALETTE["red"]},
            2: {"name": "VEXER", "x": 1080.0, "y": 556.0, "home_x": 1080.0, "facing": -1, "hp": 140, "max_hp": 140, "alive": True, "respawn": 0.0, "aggro": False, "cd": 0.0, "windup": 0.0, "flash": 0.0, "pdir": -1, "dmg": (18, 26), "reward": 180, "col": (255, 80, 40)},
        }

        # Ambient pedestrians & traffic
        self.peds = [
            {"x": 400.0, "y": 574.0, "dir": 1, "spd": 48.0, "col": (66, 78, 96), "umbrella": PALETTE["cyan"]},
            {"x": 860.0, "y": 570.0, "dir": -1, "spd": 42.0, "col": (74, 62, 82), "umbrella": PALETTE["purple"]},
            {"x": 1160.0, "y": 700.0, "dir": -1, "spd": 56.0, "col": (58, 70, 80), "umbrella": PALETTE["amber"]},
        ]
        self._cars = [
            {"x": 200.0, "y": 608.0, "spd": 240.0, "base_spd": 240.0, "dir": 1, "col": PALETTE["cyan"], "w": 122},
            {"x": 980.0, "y": 652.0, "spd": 290.0, "base_spd": 290.0, "dir": -1, "col": PALETTE["amber"], "w": 114},
        ]

        # Atmosphere
        self._lamp_xs = (296, 628, 944)
        self._steam = [[626.0 + random.uniform(-6, 6), 636.0, random.random()] for _ in range(10)]
        self._rain = [[random.uniform(0, VIRTUAL_W), random.uniform(0, VIRTUAL_H), random.uniform(270, 410)] for _ in range(105)]
        self._popups: list[dict] = []

        # UI / Dialogue
        self._mpos = (0, 0)
        self.bubble = ""
        self.bubble_t = 0.0
        self.modal = ""  # "" | "barber" | "mart" | "dialog"
        self.dialog_npc: dict | None = None
        self.dialog_lines: list[str] = []
        self.dialog_actions: list[tuple[str, str, tuple[int, int, int]]] = []
        self.near_zone = ""
        self.near_npc: dict | None = None
        self.near_drop: dict | None = None

        # Optional painted player sprite & NPC sprites (same style as operator.png)
        self._char_png = None
        self._char_flip = None
        self._npc_sprites: dict[str, tuple[pygame.Surface, pygame.Surface]] = {}
        try:
            cp = resource_path("assets", "character", "operator.png")
            if cp.exists():
                self._char_png = pygame.image.load(str(cp)).convert_alpha()
                self._char_flip = pygame.transform.flip(self._char_png, True, False)
            for sname, base_file, tint in (
                ("kira", "npc_kira.png", None),
                ("kai", "npc_kai.png", None),
                ("mara", "npc_mara.png", None),
                ("toko", "npc_toko.png", None),
                ("ghost", "npc_ghost.png", None),
                ("pulse", "npc_kira.png", (190, 255, 225)),
                ("byte", "npc_ghost.png", (255, 220, 170)),
                ("zero_doc", "npc_toko.png", (180, 255, 210)),
                ("cap", "npc_toko.png", (235, 210, 180)),
                ("vexer", "npc_kai.png", (255, 195, 145)),
            ):
                sp_path = resource_path("assets", "character", base_file)
                if sp_path.exists():
                    im = pygame.image.load(str(sp_path)).convert_alpha()
                    if tint is not None:
                        tm = pygame.Surface(im.get_size(), pygame.SRCALPHA)
                        tm.fill((*tint, 255))
                        im.blit(tm, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
                    self._npc_sprites[sname] = (im, pygame.transform.flip(im, True, False))
        except Exception:
            pass

    @property
    def npcs(self) -> list[dict]:
        return self._npcs_by_d[self.district]

    @property
    def zones(self) -> dict[str, pygame.Rect]:
        return {k: r for k, _s, _sub, _c, r in DISTRICT_ZONES[self.district]}

    # --- Persistence helpers ---
    def _quest_step(self) -> int:
        return int(self.engine.db.get_setting("street_quest", "0") or 0)

    def _set_quest_step(self, step: int) -> None:
        if step > self._quest_step():
            self.engine.db.set_setting("street_quest", str(step))

    def _drops_collected(self) -> int:
        return sum(1 for dc in DATA_CASES if self.engine.db.get_setting(dc["id"], "0") == "1")

    def _quest_lines(self) -> list[str]:
        out = []
        st = self._quest_step()
        if st == 0:
            out.append("1. Дело KAI [0/3]: KIRA (NEON ROW)")
        elif st == 1:
            out.append("1. Дело KAI [1/3]: MARA или TOKO")
        elif st == 2:
            out.append("1. Дело KAI [2/3]: Бой с KAI у ALLEY")
        elif self.engine.db.get_setting("ghost_paid", "0") != "1":
            out.append("1. Дело KAI [3/3]: GHOST / rival.lab")
        else:
            out.append("1. Дело KAI: Закрыто ✓")

        if self.engine.db.get_setting("drop_quest", "0") == "done":
            out.append("2. Дропы: Закрыто ✓")
        elif self.engine.db.get_setting("drop_quest", "0") == "1":
            out.append(f"2. Дропы [{self._drops_collected()}/3]: Собери и к PULSE")
        if self.engine.db.get_setting("vexer_done", "0") == "1":
            out.append("3. Порт: VEXER побеждён ✓")
        elif self.engine.db.get_setting("docks_quest", "0") == "1":
            out.append("3. Порт: Победи VEXER (BLACK DOCKS)")
        return out

    def on_enter(self) -> None:
        self.modal = ""
        self.dialog_npc = None
        self.player_hp = int(self.engine.db.get_setting("player_hp", "100") or 100)
        self.stamina = 100.0
        self.district = 0
        self.px, self.py = 160.0, 560.0
        self.vx = self.vy = 0.0
        for e in self._enemies.values():
            e["aggro"] = False
            e["windup"] = 0.0
        self.bubble = ""
        self.bubble_t = 0.0

    def _switch_district(self, new_d: int, enter_from: str) -> None:
        self.district = max(0, min(len(DISTRICT_NAMES) - 1, new_d))
        self.px = 78.0 if enter_from == "left" else VIRTUAL_W - 78.0
        self.vx = 0.0
        self.modal = ""
        self.dialog_npc = None
        self._popups = []
        self.engine.sfx.play("click")
        self._say(f"Район: {DISTRICT_NAMES[self.district]}", 2.4)

    def _say(self, text: str, dur: float = 3.2) -> None:
        self.bubble = text
        self.bubble_t = dur

    def _popup(self, x: float, y: float, txt: str, col: tuple[int, int, int]) -> None:
        self._popups.append({"x": x, "y": y, "txt": txt, "col": col, "life": 0.95})

    def _shake(self, mag: float = 6.0, dur: float = 0.16) -> None:
        self.shake_mag = max(self.shake_mag, mag)
        self.shake_t = max(self.shake_t, dur)

    # --- Dialogues ---
    def _open_npc_dialog(self, npc: dict) -> None:
        self.dialog_npc = npc
        self.modal = "dialog"
        nid = npc["id"]
        st = self._quest_step()

        if nid == "kira":
            if st == 0:
                self._set_quest_step(1)
                self._popup(npc["x"], npc["y"] - 125, "КВЕСТ 1 ОБНОВЛЁН", PALETTE["cyan"])
                self.dialog_lines = [
                    "«Рада видеть тебя вне терминала. У нас проблема на районе.»",
                    "«KAI перехватил тестовый ключ и прячет его на 10.10.0.55.»",
                    "«Поговори с MARA или TOKO, а потом загляни в CYBER PLAZA справа.»",
                ]
            else:
                self.dialog_lines = [
                    "«Я прикрываю логи SOC. Дальше на восток — CYBER PLAZA и BLACK DOCKS.»",
                    "«Главное — после уличного дела пробей rival.lab (10.10.0.55) в ATX-OS.»",
                ]
            self.dialog_actions = [("Принял", "close", PALETTE["cyan"])]
        elif nid == "mara":
            if st == 1 and self.engine.db.get_setting("mara_tip", "0") != "1":
                self.engine.db.set_setting("mara_tip", "1")
                self._set_quest_step(2)
                self.engine.db.add_credits(40)
                self._popup(npc["x"], npc["y"] - 125, "+40 CR", PALETTE["green"])
                self.dialog_lines = [
                    "«Вчера KAI бормотал про свой сервер rival.lab (порт 8081 и SSH).»",
                    "«Держи 40 CR за наводку и заглядывай на стрижку.»",
                ]
            else:
                self.dialog_lines = ["«Новый стиль и цвет — 80 CR. Освежить образ?»"]
            self.dialog_actions = [("Открыть BARBER", "open_barber", PALETTE["purple"]), ("Закрыть", "close", PALETTE["muted"])]
        elif nid == "toko":
            if st == 1 and self.engine.db.get_setting("toko_tip", "0") != "1":
                self.engine.db.set_setting("toko_tip", "1")
                self._set_quest_step(2)
                self.engine.db.add_credits(40)
                self._popup(npc["x"], npc["y"] - 125, "+40 CR", PALETTE["green"])
                self.dialog_lines = [
                    "«KAI забыл у меня чек с IP 10.10.0.55! Держи 40 CR за помощь.»",
                    "«Возьми энергетик или аптечку — в порту BLACK DOCKS ещё жестче.»",
                ]
            else:
                self.dialog_lines = ["«Работаем 24/7! Энергетик, кофе и аптечки всегда в наличии.»"]
            self.dialog_actions = [("Открыть 24/7 MART", "open_mart", PALETTE["amber"]), ("Закрыть", "close", PALETTE["muted"])]
        elif nid == "ghost":
            if st >= 3 and self.engine.db.get_setting("ghost_paid", "0") != "1":
                self.engine.db.set_setting("ghost_paid", "1")
                self.engine.db.add_credits(90)
                self.engine.sfx.play("level_up")
                self._popup(npc["x"], npc["y"] - 125, "+90 CR", PALETTE["green"])
                self.dialog_lines = [
                    "«Чистая работа. Держи гонорар 90 CR.»",
                    "«Главный узел в ATX-OS — vault.lab (10.10.0.99). И проверь BLACK DOCKS.»",
                ]
                self.dialog_actions = [("Спасибо, GHOST", "close", PALETTE["green"])]
            else:
                self.dialog_lines = [
                    "«Закрой дело с KAI у ALLEY — получишь гонорар 90 CR.»",
                    "«Или купи маршрут на 10.10.0.55 прямо сейчас за 60 CR.»",
                ]
                self.dialog_actions = [("Купить IP (60 CR)", "buy_route", PALETTE["green"]), ("Уйти", "close", PALETTE["muted"])]
        elif nid == "pulse":
            dq = self.engine.db.get_setting("drop_quest", "0")
            cnt = self._drops_collected()
            if dq == "0":
                self.engine.db.set_setting("drop_quest", "1")
                self._popup(npc["x"], npc["y"] - 125, "НОВЫЙ КВЕСТ: ДРОПЫ", PALETTE["cyan"])
                self.dialog_lines = [
                    "«Йо! Я потерял 3 жёлтых дата-кейса по всем трём улицам:»",
                    "«NEON ROW, CYBER PLAZA и BLACK DOCKS. Подбирай на [E]!»",
                    "«Принесёшь все 3 — отсыплю 110 CR и +Focus.»",
                ]
                self.dialog_actions = [("Берусь!", "close", PALETTE["cyan"])]
            elif dq == "1" and cnt >= 3:
                self.engine.db.set_setting("drop_quest", "done")
                self.engine.db.add_credits(110)
                needs = self.engine.db.get_needs()
                needs["focus"] = min(100.0, needs.get("focus", 80.0) + 35.0)
                self.engine.db.save_needs(**needs)
                self.engine.sfx.play("level_up")
                self._popup(npc["x"], npc["y"] - 125, "+110 CR", PALETTE["green"])
                self.dialog_lines = ["«Все три кейса целы! Вот твои 110 CR и двойной эспрессо.»"]
                self.dialog_actions = [("Круто!", "close", PALETTE["green"])]
            elif dq == "1":
                self.dialog_lines = [f"«Собрано {cnt}/3 дата-кейса. Остальные лежат в других районах!»"]
                self.dialog_actions = [("Ищу", "close", PALETTE["cyan"])]
            else:
                self.dialog_lines = ["«Спасиб за кейсы, район в долгу!»"]
                self.dialog_actions = [("Бывай", "close", PALETTE["muted"])]
        elif nid == "byte":
            self.engine.db.set_setting("docks_quest", "1")
            if self.engine.db.get_setting("vexer_done", "0") == "1":
                self.dialog_lines = ["«Слышал, ты уложил VEXER! Теперь в порту спокойно.»"]
            else:
                self.dialog_lines = [
                    "«Дальше на восток — BLACK DOCKS. Там заправляет VEXER (140 HP).»",
                    "«Бей [F/Space] и уклоняйся [C]. За него дают +180 CR!»",
                ]
            self.dialog_actions = [("Понял", "close", PALETTE["amber"])]
        elif nid == "zero_doc":
            self.dialog_lines = [
                "«Кибер-клиника открыта круглосуточно.»",
                "«Полное восстановление HP (100%) — 45 CR.»",
            ]
            self.dialog_actions = [("Вылечиться (45 CR)", "heal_doc", PALETTE["green"]), ("Закрыть", "close", PALETTE["muted"])]
        elif nid == "cap":
            self.dialog_lines = [
                "«В порту тихо, пока не подойдёшь к пирсу VEXER.»",
                "«Кстати, в терминале ATX-OS зацени netscan -> ssh vault.lab.»",
            ]
            self.dialog_actions = [("Учту", "close", PALETTE["amber"])]

    # --- Combat ---
    def _player_punch(self) -> None:
        if self.attack_cd > 0 or self.dodge_anim > 0:
            return
        self.attack_cd = 0.34
        self.attack_anim = 0.18
        self.px = max(self.MIN_X, min(self.MAX_X, self.px + self.facing * 20))
        self.engine.sfx.play("click")
        e = self._enemies.get(self.district)
        if not e or not e["alive"]:
            return
        dx, dy = e["x"] - self.px, e["y"] - self.py
        if abs(dx) < 92 and abs(dy) < 54 and (dx * self.facing >= -22):
            dmg = random.randint(20, 32)
            e["hp"] = max(0, e["hp"] - dmg)
            e["flash"] = 0.16
            e["aggro"] = True
            e["windup"] = 0.0
            e["x"] = max(self.MIN_X + 20, min(self.MAX_X - 20, e["x"] + (32 if dx >= 0 else -32)))
            self._shake(7.0, 0.15)
            self.engine.spawn_sparks(e["x"], e["y"] - 78, PALETTE["amber"], 14)
            self._popup(e["x"], e["y"] - 118, f"-{dmg}", PALETTE["amber"])
            self.engine.sfx.play("error")
            if e["hp"] <= 0:
                self._enemy_defeated(e)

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

    def _enemy_defeated(self, e: dict) -> None:
        e["alive"] = False
        e["aggro"] = False
        e["respawn"] = 24.0
        reward = e["reward"]
        self.engine.db.add_credits(reward)
        self.engine.db.set_setting("player_hp", str(self.player_hp))
        needs = self.engine.db.get_needs()
        needs["mood"] = min(100.0, needs.get("mood", 70.0) + 15.0)
        self.engine.db.save_needs(**needs)
        if e["name"] == "KAI":
            self._set_quest_step(3)
            self.engine.db.set_setting("rival_revenge", "1")
            self._say("KAI повержен! К GHOST за наградой или в ATX-OS (rival.lab)!", 4.2)
        elif e["name"] == "VEXER":
            self.engine.db.set_setting("vexer_done", "1")
            self._say(f"VEXER повержен! Порт чист! +{reward} CR!", 4.2)
        self.engine.sfx.play("level_up")
        self.engine.spawn_sparks(e["x"], e["y"] - 60, PALETTE["amber"], 28)
        self._popup(e["x"], e["y"] - 135, f"+{reward} CR", PALETTE["green"])

    def _player_knocked_out(self) -> None:
        self.modal = ""
        self.player_hp = 35
        self._set_quest_step(3)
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
        elif name == "clinic":
            self._open_npc_dialog(self.npcs[2])
        elif name == "cafe":
            self._open_npc_dialog(self.npcs[0])
        elif name in ("alley", "pier"):
            e = self._enemies.get(self.district)
            if e and e["alive"]:
                e["aggro"] = True
                self._say(f"{e['name']} атакует! Бей [F/Space] или уклоняйся [C]!", 3.2)
                self.engine.sfx.play("alarm")
            else:
                self._say("Здесь пока тихо.", 2.2)
        elif name == "metro":
            self._switch_district(2, "left")
        elif name == "shed":
            self._say("В тайнике заметка: 'Попробуй в ATX-OS: ssh vault.lab'", 3.6)
        else:
            self._say("Закрыто на ночь.", 2.0)

    # --- Input ---
    def handle_event(self, event: pygame.event.Event, mpos: tuple[int, int]) -> None:
        self._mpos = mpos
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if self.modal:
                    self.modal = ""
                    self.dialog_npc = None
                else:
                    self.engine.db.set_setting("player_hp", str(self.player_hp))
                    self.engine.switch_scene("room")
                return
            if self.modal:
                if event.key == pygame.K_e and self.modal == "dialog":
                    self.modal = ""
                    self.dialog_npc = None
                return
            if event.key == pygame.K_e:
                if self.near_drop is not None:
                    self.engine.db.set_setting(self.near_drop["id"], "1")
                    self.engine.sfx.play("level_up")
                    self.engine.spawn_sparks(self.near_drop["x"], self.near_drop["y"] - 16, PALETTE["amber"], 18)
                    self._popup(self.near_drop["x"], self.near_drop["y"] - 40, f"КЕЙС {self._drops_collected()}/3", PALETTE["amber"])
                    self._say(f"Подобран дата-кейс! ({self._drops_collected()}/3)", 3.0)
                elif self.near_npc is not None:
                    self.engine.sfx.play("click")
                    self._open_npc_dialog(self.near_npc)
                elif self.near_zone:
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
        if self.modal == "dialog":
            card = pygame.Rect(VIRTUAL_W // 2 - 330, 420, 660, 210)
            if pygame.Rect(card.right - 36, card.y + 12, 24, 24).collidepoint(mpos):
                self.modal = ""
                self.dialog_npc = None
                return
            bw = 186
            for i, (_lbl, action, _col) in enumerate(self.dialog_actions):
                br = pygame.Rect(card.x + 24 + i * (bw + 12), card.bottom - 52, bw, 36)
                if br.collidepoint(mpos):
                    if action == "close":
                        self.modal = ""
                        self.dialog_npc = None
                    elif action == "open_barber":
                        self.modal = "barber"
                    elif action == "open_mart":
                        self.modal = "mart"
                    elif action == "heal_doc":
                        cr = int(self.engine.db.get_room_state().get("credits", 0))
                        if cr < 45:
                            self._say(f"Нужно 45 CR (у тебя {cr} CR)!")
                            self.engine.sfx.play("error")
                        else:
                            self.engine.db.set_credits(cr - 45)
                            self.player_hp = 100
                            self.engine.db.set_setting("player_hp", "100")
                            self.engine.sfx.play("level_up")
                            self._popup(self.px, self.py - 120, "+100 HP", PALETTE["green"])
                            self._say("ZERO_DOC полностью восстановил HP!")
                            self.modal = ""
                            self.dialog_npc = None
                    elif action == "buy_route":
                        cr = int(self.engine.db.get_room_state().get("credits", 0))
                        if cr < 60:
                            self._say(f"Нужно 60 CR (у тебя {cr} CR)!")
                            self.engine.sfx.play("error")
                        else:
                            self.engine.db.set_credits(cr - 60)
                            self.engine.db.set_setting("rival_revenge", "1")
                            self._set_quest_step(3)
                            self.engine.sfx.play("level_up")
                            self._say("GHOST слил IP 10.10.0.55 (rival.lab)! Проверь ATX-OS!")
                            self.modal = ""
                            self.dialog_npc = None
                    return
            return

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

    # --- Update ---
    def update(self, dt: float) -> None:
        self._t += dt
        self.attack_cd = max(0.0, self.attack_cd - dt)
        self.attack_anim = max(0.0, self.attack_anim - dt)
        self.dodge_cd = max(0.0, self.dodge_cd - dt)
        self.dodge_anim = max(0.0, self.dodge_anim - dt)
        self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.shake_t > 0:
            self.shake_t = max(0.0, self.shake_t - dt)
            if self.shake_t <= 0:
                self.shake_mag = 0.0
        if self.bubble_t > 0:
            self.bubble_t -= dt
            if self.bubble_t <= 0:
                self.bubble = ""

        for d in self._rain:
            d[1] += d[2] * dt
            d[0] -= 52 * dt
            if d[1] > VIRTUAL_H or d[0] < 0:
                d[0] = random.uniform(0, VIRTUAL_W + 60)
                d[1] = -10
        for s in self._steam:
            s[2] += dt * 0.45
            if s[2] > 1.0:
                s[2] = 0.0
                s[0] = 626.0 + random.uniform(-10, 10)
        self._popups = [dict(p, y=p["y"] - 44 * dt, life=p["life"] - dt) for p in self._popups if p["life"] - dt > 0]

        for n in self.npcs:
            if n["patrol"] > 0 and n["spd"] > 0:
                n["x"] += n["dir"] * n["spd"] * dt
                if n["x"] < n["base_x"] - n["patrol"]:
                    n["dir"] = 1
                elif n["x"] > n["base_x"] + n["patrol"]:
                    n["dir"] = -1

        for ped in self.peds:
            ped["x"] += ped["dir"] * ped["spd"] * dt
            if ped["dir"] > 0 and ped["x"] > VIRTUAL_W + 40:
                ped["x"] = -40
            elif ped["dir"] < 0 and ped["x"] < -40:
                ped["x"] = VIRTUAL_W + 40

        for car in self._cars:
            ahead = (car["dir"] > 0 and 0 < self.px - (car["x"] + car["w"]) < 130) or (car["dir"] < 0 and 0 < car["x"] - self.px < 130)
            in_lane = abs(self.py - (car["y"] + 22)) < 26
            target_spd = 0.0 if (ahead and in_lane) else car["base_spd"]
            car["spd"] += (target_spd - car["spd"]) * min(1.0, dt * 6.0)
            car["x"] += car["spd"] * car["dir"] * dt
            if car["dir"] > 0 and car["x"] > VIRTUAL_W + 150:
                car["x"] = -car["w"] - 40
            elif car["dir"] < 0 and car["x"] < -car["w"] - 150:
                car["x"] = VIRTUAL_W + 40
            if not self.modal and self.hit_flash <= 0 and self.dodge_anim <= 0 and car["spd"] > 120:
                if abs(self.py - (car["y"] + 22)) < 20 and car["x"] - 8 < self.px < car["x"] + car["w"] + 8:
                    self.py = self.ROAD_Y_TOP - 24 if self.py < car["y"] + 22 else self.ROAD_Y_BOT + 18
                    self._damage_player(10, "HIT!")

        # Player free movement + seamless district edge travel
        if not self.modal:
            keys = pygame.key.get_pressed()
            mx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
            my = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
            moving = mx != 0 or my != 0
            want_sprint = bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]) and moving and self.stamina > 2
            self.sprinting = want_sprint
            self.stamina = max(0.0, self.stamina - 28.0 * dt) if want_sprint else min(100.0, self.stamina + 20.0 * dt)
            max_spd = 345.0 if want_sprint else 218.0
            if moving:
                mag = math.hypot(mx, my)
                tvx, tvy = (mx / mag) * max_spd, (my / mag) * (max_spd * 0.72)
                if mx != 0:
                    self.facing = 1 if mx > 0 else -1
                self.walking = True
            else:
                tvx = tvy = 0.0
                self.walking = False
            blend = min(1.0, dt * 11.0)
            self.vx += (tvx - self.vx) * blend
            self.vy += (tvy - self.vy) * blend
            self.px += self.vx * dt
            self.py = max(self.MIN_Y, min(self.MAX_Y, self.py + self.vy * dt))
            if self.px > VIRTUAL_W - 22:
                if self.district < len(DISTRICT_NAMES) - 1:
                    self._switch_district(self.district + 1, "left")
                else:
                    self.px = VIRTUAL_W - 22
            elif self.px < 22:
                if self.district > 0:
                    self._switch_district(self.district - 1, "right")
                else:
                    self.px = 22

        # Nearest drop, NPC & building
        self.near_drop = None
        for dc in DATA_CASES:
            if dc["district"] == self.district and self.engine.db.get_setting(dc["id"], "0") != "1":
                if math.hypot(self.px - dc["x"], self.py - dc["y"]) < 60:
                    self.near_drop = dc
                    break

        self.near_npc = None
        best_nd = 78.0
        for n in self.npcs:
            d = math.hypot(self.px - n["x"], self.py - n["y"])
            if d < best_nd:
                best_nd = d
                self.near_npc = n

        self.near_zone = ""
        if self.py < 582:
            best_d = 9999.0
            for key, _s, _sub, _c, r in DISTRICT_ZONES[self.district]:
                d = abs(self.px - r.centerx)
                if d < r.w * 0.56 and d < best_d:
                    best_d = d
                    self.near_zone = key

        # Active district enemy AI
        e = self._enemies.get(self.district)
        if e:
            e["flash"] = max(0.0, e["flash"] - dt)
            if not e["alive"]:
                e["respawn"] -= dt
                if e["respawn"] <= 0:
                    e["alive"] = True
                    e["hp"] = e["max_hp"]
                    e["x"] = e["home_x"]
                    e["aggro"] = False
            else:
                e["cd"] = max(0.0, e["cd"] - dt)
                dist = math.hypot(self.px - e["x"], self.py - e["y"])
                if dist < 140 and not self.modal:
                    e["aggro"] = True
                if e["aggro"] and not self.modal:
                    if dist > 62:
                        dx, dy = self.px - e["x"], self.py - e["y"]
                        m = max(1.0, math.hypot(dx, dy))
                        e["x"] = max(self.MIN_X, min(self.MAX_X, e["x"] + (dx / m) * 142 * dt))
                        e["y"] = max(self.MIN_Y, min(self.MAX_Y, e["y"] + (dy / m) * 102 * dt))
                        e["facing"] = 1 if dx >= 0 else -1
                    elif e["cd"] <= 0 and e["windup"] <= 0:
                        e["windup"] = 0.34
                    if e["windup"] > 0:
                        e["windup"] -= dt
                        if e["windup"] <= 0:
                            e["cd"] = 1.15
                            if math.hypot(self.px - e["x"], self.py - e["y"]) < 82:
                                self._damage_player(random.randint(*e["dmg"]))
                else:
                    e["x"] += e["pdir"] * 42 * dt
                    e["facing"] = e["pdir"]
                    if e["x"] < e["home_x"] - 85:
                        e["pdir"] = 1
                    elif e["x"] > e["home_x"] + 85:
                        e["pdir"] = -1

    # --- Render ---
    def draw(self, surf: pygame.Surface) -> None:
        sx = int(random.uniform(-self.shake_mag, self.shake_mag)) if self.shake_t > 0 else 0
        sy = int(random.uniform(-self.shake_mag, self.shake_mag)) if self.shake_t > 0 else 0
        target = pygame.Surface((VIRTUAL_W, VIRTUAL_H)) if (sx or sy) else surf

        # District-tuned night sky palette
        tint = [(6, 9, 18), (8, 12, 24), (7, 10, 14)][self.district]
        for y in range(VIRTUAL_H):
            t = y / VIRTUAL_H
            pygame.draw.line(target, (int(tint[0] + 10 * t), int(tint[1] + 14 * t), int(tint[2] + 20 * t)), (0, y), (VIRTUAL_W, y))

        # Skyline silhouettes
        for i, (bx, bw, bh) in enumerate(((20, 120, 270), (160, 90, 330), (280, 140, 235), (470, 110, 355), (620, 150, 295), (830, 120, 345), (1010, 140, 265), (1160, 110, 315))):
            pygame.draw.rect(target, (11, 17, 28), (bx + self.district * 12 % 40, 525 - bh, bw, bh))
            for wy in range(525 - bh + 22, 410, 28):
                for wx in range(bx + 14, bx + bw - 14, 24):
                    if (wx + wy + i + self.district) % 3 == 0:
                        pygame.draw.rect(target, (0, 180, 210) if (wx + i) % 2 == 0 else (255, 170, 40), (wx, wy, 7, 10))

        # Sidewalk, road, crosswalk, manhole
        pygame.draw.rect(target, (18, 24, 34), (0, 505, VIRTUAL_W, 83))
        for tx in range(0, VIRTUAL_W, 64):
            pygame.draw.line(target, (25, 33, 46), (tx, 505), (tx, 588), 1)
        pygame.draw.line(target, PALETTE["border_hi"], (0, 588), (VIRTUAL_W, 588), 2)
        pygame.draw.rect(target, (9, 13, 20), (0, 588, VIRTUAL_W, 98))
        for cx in range(592, 668, 18):
            pygame.draw.rect(target, (44, 54, 68), (cx, 594, 10, 86), border_radius=2)
        for lx in range(0, VIRTUAL_W, 88):
            pygame.draw.rect(target, (72, 82, 98), (lx + 10, 634, 46, 4), border_radius=2)
        pygame.draw.ellipse(target, (20, 26, 36), (610, 628, 34, 16))
        pygame.draw.rect(target, (16, 22, 32), (0, 686, VIRTUAL_W, VIRTUAL_H - 686))
        pygame.draw.line(target, PALETTE["border_hi"], (0, 686), (VIRTUAL_W, 686), 2)

        # Buildings
        for key, sign, sub, col, r in DISTRICT_ZONES[self.district]:
            hov = (self.near_zone == key) and (self.near_npc is None) and (self.near_drop is None)
            if hov:
                draw_glow_rect(target, r, col, radius=10, layers=3, spread=4, max_alpha=36)
            pygame.draw.rect(target, (14, 20, 31), r, border_top_left_radius=8, border_top_right_radius=8)
            pygame.draw.rect(target, col if hov else PALETTE["border_hi"], r, 2 if hov else 1, border_top_left_radius=8, border_top_right_radius=8)
            sr = pygame.Rect(r.x + 20, r.y + 18, r.w - 40, 40)
            draw_glow_rect(target, sr, col, radius=6, layers=2, spread=3, max_alpha=36)
            pygame.draw.rect(target, (10, 16, 26), sr, border_radius=6)
            pygame.draw.rect(target, col, sr, 2, border_radius=6)
            st = get_font(17, bold=True).render(sign, True, col)
            target.blit(st, st.get_rect(center=sr.center))
            if key in ("alley", "pier"):
                arch = pygame.Rect(r.x + 34, r.y + 76, r.w - 68, r.bottom - (r.y + 76))
                pygame.draw.rect(target, (5, 7, 12), arch, border_top_left_radius=18, border_top_right_radius=18)
                pygame.draw.rect(target, (44, 16, 26), arch, 1, border_top_left_radius=18, border_top_right_radius=18)
            else:
                awning = pygame.Rect(r.x + 12, r.y + 70, r.w - 24, 12)
                pygame.draw.rect(target, (18, 26, 38), awning, border_radius=3)
                pygame.draw.line(target, col, (awning.x, awning.bottom), (awning.right, awning.bottom), 2)
                win_r = pygame.Rect(r.x + 22, r.y + 96, r.w - 102, 74)
                pygame.draw.rect(target, (18, 28, 42), win_r, border_radius=4)
                pygame.draw.rect(target, col, win_r, 1, border_radius=4)
                door = pygame.Rect(r.right - 66, r.bottom - 108, 44, 108)
                pygame.draw.rect(target, (8, 13, 21), door, border_top_left_radius=4, border_top_right_radius=4)
                pygame.draw.rect(target, col, door, 1, border_top_left_radius=4, border_top_right_radius=4)
                pygame.draw.circle(target, PALETTE["amber"], (door.x + 9, door.centery + 8), 3)
            refl = pygame.Surface((r.w - 20, 26), pygame.SRCALPHA)
            pygame.draw.ellipse(refl, (*col, 22), refl.get_rect())
            target.blit(refl, (r.x + 10, 592))
            if hov:
                tt = get_font(12, bold=True).render(f"[E] {sub}", True, col)
                pr = tt.get_rect(center=(r.centerx, r.y - 16)).inflate(16, 8)
                pygame.draw.rect(target, (10, 16, 26), pr, border_radius=6)
                pygame.draw.rect(target, col, pr, 1, border_radius=6)
                target.blit(tt, tt.get_rect(center=pr.center))

        # Street lamps & steam
        for lx in self._lamp_xs:
            pygame.draw.rect(target, (34, 44, 60), (lx - 3, 396, 6, 130))
            pygame.draw.rect(target, PALETTE["cyan"], (lx - 10, 392, 20, 5), border_radius=2)
            cone = pygame.Surface((120, 145), pygame.SRCALPHA)
            pygame.draw.polygon(cone, (110, 220, 255, 16), [(50, 0), (70, 0), (120, 145), (0, 145)])
            target.blit(cone, (lx - 60, 396))
        for sx_p, sy_p, life in self._steam:
            alpha = int((1.0 - life) * 42)
            if alpha > 2:
                sm = pygame.Surface((32, 32), pygame.SRCALPHA)
                pygame.draw.circle(sm, (190, 210, 230, alpha), (16, 16), int(6 + life * 9))
                target.blit(sm, (int(sx_p - 16 + math.sin(life * 5) * 8), int(sy_p - life * 54 - 16)))

        # Collectible Data Case in this district
        for dc in DATA_CASES:
            if dc["district"] == self.district and self.engine.db.get_setting(dc["id"], "0") != "1":
                dy = dc["y"] - 14 + int(math.sin(self._t * 4.0) * 4)
                dr = pygame.Rect(int(dc["x"]) - 12, int(dy) - 10, 24, 18)
                draw_glow_rect(target, dr, PALETTE["amber"], radius=4, layers=2, spread=3, max_alpha=42)
                pygame.draw.rect(target, (44, 34, 12), dr, border_radius=4)
                pygame.draw.rect(target, PALETTE["amber"], dr, 2, border_radius=4)
                if self.near_drop is dc:
                    dt_lbl = get_font(11, bold=True).render("[E] DATA CASE", True, PALETTE["amber"])
                    target.blit(dt_lbl, dt_lbl.get_rect(center=(dr.centerx, dr.y - 12)))

        # Edge travel indicators
        fe = get_font(12, bold=True)
        if self.district > 0:
            lt = fe.render(f"◂ {DISTRICT_NAMES[self.district - 1]}", True, PALETTE["cyan"])
            target.blit(lt, (16, 540))
        if self.district < len(DISTRICT_NAMES) - 1:
            rt = fe.render(f"{DISTRICT_NAMES[self.district + 1]} ▸", True, PALETTE["cyan"])
            target.blit(rt, (VIRTUAL_W - rt.get_width() - 16, 540))

        # Depth-sort actors & cars
        drawables: list[tuple[float, callable]] = []
        for car in self._cars:
            drawables.append((car["y"] + 26, lambda c=car: self._draw_car(target, c)))
        for ped in self.peds:
            drawables.append((ped["y"], lambda p=ped: self._draw_ped(target, p)))
        for npc in self.npcs:
            drawables.append((npc["y"], lambda n=npc: self._draw_npc(target, n)))
        e = self._enemies.get(self.district)
        if e and e["alive"]:
            drawables.append((e["y"], lambda en=e: self._draw_enemy(target, en)))
        drawables.append((self.py, lambda: self._draw_player(target)))
        drawables.sort(key=lambda item: item[0])
        for _, fn in drawables:
            fn()

        # Draw NPC prompt tags on top of all actors so the player never overlaps them
        if self.near_npc is not None and not self.modal:
            n = self.near_npc
            lbl = f"[E] {n['name']} · {n['role']}"
            lt = get_font(11, bold=True).render(lbl, True, n["col"])
            pr = lt.get_rect(center=(int(n["x"]), int(n["y"]) - 196)).inflate(14, 6)
            pygame.draw.rect(target, (10, 16, 26), pr, border_radius=5)
            pygame.draw.rect(target, n["col"], pr, 1, border_radius=5)
            target.blit(lt, lt.get_rect(center=pr.center))

        for dx, dy, _spd in self._rain:
            pygame.draw.line(target, (110, 185, 220), (int(dx), int(dy)), (int(dx) - 4, int(dy) + 14), 1)
        fp = get_font(14, bold=True)
        for p in self._popups:
            pt = fp.render(p["txt"], True, p["col"])
            target.blit(pt, pt.get_rect(center=(int(p["x"]), int(p["y"]))))

        # Top-left HUD
        cr = int(self.engine.db.get_room_state().get("credits", 0))
        hud = pygame.Rect(18, 16, 296, 68)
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
        target.blit(f11.render(DISTRICT_NAMES[self.district], True, PALETTE["cyan"]), (204, 46))

        # Quest stack
        for i, ql in enumerate(self._quest_lines()):
            qw = max(240, f11.size(ql)[0] + 22)
            qr = pygame.Rect(18, 92 + i * 28, qw, 24)
            pygame.draw.rect(target, (10, 16, 26), qr, border_radius=5)
            pygame.draw.rect(target, PALETTE["green"] if "✓" in ql else PALETTE["amber"], qr, 1, border_radius=5)
            target.blit(f11.render(ql, True, PALETTE["green"] if "✓" in ql else PALETTE["amber"]), (qr.x + 10, qr.y + 5))

        # Minimap (with 3-district indicator strip)
        mm = pygame.Rect(VIRTUAL_W - 216, 16, 198, 68)
        pygame.draw.rect(target, (8, 13, 22), mm, border_radius=8)
        pygame.draw.rect(target, PALETTE["cyan"], mm, 1, border_radius=8)
        for _k, _s, _sub, col, zr in DISTRICT_ZONES[self.district]:
            mx = mm.x + int(zr.centerx / VIRTUAL_W * mm.w)
            pygame.draw.rect(target, col, (mx - 6, mm.y + 12, 12, 10), border_radius=2)
        pygame.draw.line(target, (52, 64, 80), (mm.x + 6, mm.y + 42), (mm.right - 6, mm.y + 42), 8)
        for n in self.npcs:
            pygame.draw.circle(target, n["col"], (mm.x + int(n["x"] / VIRTUAL_W * mm.w), mm.y + 30), 2)
        if e and e["alive"]:
            pygame.draw.circle(target, e["col"], (mm.x + int(e["x"] / VIRTUAL_W * mm.w), mm.y + 32), 4)
        pygame.draw.circle(target, PALETTE["green"], (mm.x + int(self.px / VIRTUAL_W * mm.w), mm.y + 24 + int((self.py - self.MIN_Y) / max(1, self.MAX_Y - self.MIN_Y) * 34)), 4)

        if self.bubble and not self.modal:
            # Clean borderless GTA-style subtitle at bottom-left with soft shadow (no box!)
            f = get_font(13, bold=True)
            alpha = min(255, int(self.bubble_t * 255 * 1.6))
            sh = f.render(self.bubble, True, (0, 0, 0))
            tx = f.render(self.bubble, True, PALETTE["text"])
            sh.set_alpha(alpha)
            tx.set_alpha(alpha)
            target.blit(sh, (25, VIRTUAL_H - 31))
            target.blit(tx, (24, VIRTUAL_H - 32))

        if self.modal:
            self._draw_modal(target)
        if sx or sy:
            surf.fill((0, 0, 0))
            surf.blit(target, (sx, sy))

    def _draw_car(self, surf: pygame.Surface, car: dict) -> None:
        r = pygame.Rect(int(car["x"]), int(car["y"]), car["w"], 34)
        sh = pygame.Surface((r.w + 8, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 130), sh.get_rect())
        surf.blit(sh, (r.x - 4, r.bottom - 5))
        pygame.draw.rect(surf, (14, 20, 32), r, border_radius=8)
        pygame.draw.rect(surf, car["col"], r, 2, border_radius=8)
        cab = pygame.Rect(r.x + 24, r.y - 12, r.w - 48, 16)
        pygame.draw.rect(surf, (22, 34, 52), cab, border_top_left_radius=6, border_top_right_radius=6)
        pygame.draw.rect(surf, car["col"], cab, 1, border_top_left_radius=6, border_top_right_radius=6)
        pygame.draw.circle(surf, (10, 12, 16), (r.x + 24, r.bottom), 8)
        pygame.draw.circle(surf, (10, 12, 16), (r.right - 24, r.bottom), 8)
        hx = r.right if car["dir"] > 0 else r.x
        tx = r.x if car["dir"] > 0 else r.right - 6
        pygame.draw.rect(surf, PALETTE["red"], (tx, r.y + 8, 6, 12), border_radius=2)
        beam = pygame.Surface((78, 28), pygame.SRCALPHA)
        pygame.draw.polygon(beam, (*car["col"], 42), [(0, 8), (78, 0), (78, 28), (0, 20)] if car["dir"] > 0 else [(78, 8), (0, 0), (0, 28), (78, 20)])
        surf.blit(beam, (hx if car["dir"] > 0 else hx - 78, r.y + 3))

    def _draw_ped(self, surf: pygame.Surface, p: dict) -> None:
        px, py = int(p["x"]), int(p["y"])
        bob = int(math.sin(self._t * 7.5 + px * 0.05) * 2)
        pygame.draw.ellipse(surf, (0, 0, 0), (px - 14, py - 4, 28, 7))
        pygame.draw.rect(surf, p["col"], (px - 9, py - 56 + bob, 18, 42), border_radius=4)
        pygame.draw.circle(surf, (200, 180, 170), (px, py - 66 + bob), 8)
        pygame.draw.line(surf, (160, 170, 180), (px + 6, py - 42 + bob), (px + 6, py - 84 + bob), 2)
        pygame.draw.arc(surf, p["umbrella"], (px - 16, py - 94 + bob, 44, 22), 0, math.pi, 3)

    def _draw_npc(self, surf: pygame.Surface, n: dict) -> None:
        nx, ny = int(n["x"]), int(n["y"])
        bob = int(math.sin(self._t * (4.0 if n["spd"] > 0 else 2.4) + nx * 0.03) * 2)
        sh = pygame.Surface((62, 14), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 125), sh.get_rect())
        surf.blit(sh, (nx - 31, ny - 7))
        pair = self._npc_sprites.get(n["id"])
        top_y = ny - 188
        if pair is not None:
            # Base sprite faces left except kira/pulse which face right
            right_facing_base = n["id"] in ("kira", "pulse")
            sp = pair[0] if (n["dir"] >= 0) == right_facing_base else pair[1]
            surf.blit(sp, (nx - sp.get_width() // 2, ny - sp.get_height() + bob + 6))
            top_y = ny - sp.get_height() - 10
        else:
            pygame.draw.rect(surf, n["coat"], (nx - 16, ny - 84 + bob, 32, 54), border_radius=6)
            pygame.draw.rect(surf, n["col"], (nx - 16, ny - 84 + bob, 32, 54), 1, border_radius=6)
            pygame.draw.circle(surf, (214, 186, 170), (nx, ny - 98 + bob), 12)
            top_y = ny - 122
        if self.near_npc is not n:
            lt = get_font(11, bold=True).render(n["name"], True, PALETTE["text"])
            sh_t = get_font(11, bold=True).render(n["name"], True, (0, 0, 0))
            surf.blit(sh_t, sh_t.get_rect(center=(nx + 1, top_y + 1)))
            surf.blit(lt, lt.get_rect(center=(nx, top_y)))

    def _draw_enemy(self, surf: pygame.Surface, e: dict) -> None:
        kx, ky = int(e["x"]), int(e["y"])
        bob = int(math.sin(self._t * (8.0 if e["aggro"] else 2.8)) * (3 if e["aggro"] else 2))
        sh = pygame.Surface((74, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 135), sh.get_rect())
        surf.blit(sh, (kx - 37, ky - 8))
        rim = PALETTE["amber"] if e["windup"] > 0 else e["col"]
        pair = self._npc_sprites.get(e["name"].lower())
        top_y = ky - 194
        if pair is not None:
            sp = pair[0] if e["facing"] < 0 else pair[1]
            surf.blit(sp, (kx - sp.get_width() // 2, ky - sp.get_height() + bob + 6))
            if e["flash"] > 0:
                fl = pygame.Surface(sp.get_size(), pygame.SRCALPHA)
                fl.fill((255, 220, 220, 140))
                surf.blit(fl, (kx - sp.get_width() // 2, ky - sp.get_height() + bob + 6), special_flags=pygame.BLEND_RGBA_ADD)
            top_y = ky - sp.get_height() + 6
        else:
            col = (255, 220, 220) if e["flash"] > 0 else (28, 14, 24)
            pygame.draw.rect(surf, col, (kx - 19, ky - 88, 38, 56), border_radius=6)
            pygame.draw.rect(surf, rim, (kx - 19, ky - 88, 38, 56), 2, border_radius=6)
            top_y = ky - 132
        bw = 62
        pygame.draw.rect(surf, (20, 12, 18), (kx - bw // 2, top_y, bw, 6), border_radius=3)
        pygame.draw.rect(surf, e["col"], (kx - bw // 2, top_y, int(bw * e["hp"] / e["max_hp"]), 6), border_radius=3)
        kt = get_font(11, bold=True).render(f"{e['name']} !" if e["windup"] > 0 else e["name"], True, rim)
        surf.blit(kt, kt.get_rect(center=(kx, top_y - 12)))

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
            ax, ay = px + self.facing * 42, py - 82
            pygame.draw.circle(surf, PALETTE["amber"], (ax, ay), 14, 2)
            pygame.draw.line(surf, PALETTE["green"], (px + self.facing * 12, ay), (ax + self.facing * 10, ay), 3)

    def _draw_modal(self, surf: pygame.Surface) -> None:
        mpos = self._mpos
        if self.modal == "dialog" and self.dialog_npc is not None:
            n = self.dialog_npc
            card = pygame.Rect(VIRTUAL_W // 2 - 330, 420, 660, 210)
            draw_glow_rect(surf, card, n["col"], radius=12, layers=3, spread=4, max_alpha=36)
            pygame.draw.rect(surf, (10, 15, 24), card, border_radius=12)
            pygame.draw.rect(surf, n["col"], card, 2, border_radius=12)
            draw_corner_ticks(surf, card, n["col"], length=12, thickness=2, pad=4)
            surf.blit(get_font(16, bold=True).render(f"{n['name']}  ·  {n['role']}", True, n["col"]), (card.x + 24, card.y + 18))
            close_r = pygame.Rect(card.right - 36, card.y + 12, 24, 24)
            draw_game_button(surf, close_r, "×", PALETTE["red"], hovered=close_r.collidepoint(mpos), font_size=12)
            ft = get_font(13)
            for i, line in enumerate(self.dialog_lines):
                surf.blit(ft.render(line, True, PALETTE["text"]), (card.x + 24, card.y + 56 + i * 28))
            bw = 186
            for i, (lbl, _act, col) in enumerate(self.dialog_actions):
                br = pygame.Rect(card.x + 24 + i * (bw + 12), card.bottom - 52, bw, 36)
                draw_game_button(surf, br, lbl, col, hovered=br.collidepoint(mpos), font_size=12)
            return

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
