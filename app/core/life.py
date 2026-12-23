"""Character customization options, room progression tiers and time-of-day palettes."""
from __future__ import annotations

from dataclasses import dataclass

OUTFITS = [
    ("hoodie", "Худи киберпанк"),
    ("techwear", "Куртка Techwear"),
    ("sweater", "Свитер инженера"),
    ("jacket", "Бомбер оператора"),
]

HAIRSTYLES = [
    ("short", "Короткая"),
    ("spiky", "Взъерошенная"),
    ("long", "Удлинённая"),
    ("beanie", "В шапке-бини"),
]

ACCESSORIES = [
    ("none", "Без аксессуара"),
    ("headphones", "Наушники"),
    ("glasses", "Очки"),
    ("visor", "Кибер-визор"),
]

ACCENT_COLORS = [
    ("#00f59b", "Неон-зелёный"),
    ("#00d2ff", "Кибер-циан"),
    ("#ffb800", "Янтарный"),
    ("#ff3366", "Глитч-розовый"),
    ("#a855f7", "Ультрафиолет"),
]

ROOM_THEMES = [
    ("beginner", "Скромная комната новичка", 0, "1 монитор, лампа, кружка"),
    ("engineer", "Студия инженера", 400, "2 монитора, мех. клавиатура, кофемашина"),
    ("master", "Лаборатория магистра", 1500, "3 монитора, неон, полка, серверная стойка"),
]

TIME_ORDER = ["morning", "day", "evening", "night"]

TIME_LABELS = {
    "morning": "Утро",
    "day": "День",
    "evening": "Вечер",
    "night": "Ночь",
}

SKY_PALETTES = {
    "morning": ("#ffbe76", "#587fa8", "#1e2736"),
    "day": ("#74b9ff", "#2c6496", "#172233"),
    "evening": ("#e17055", "#352c52", "#111622"),
    "night": ("#1b2540", "#080d18", "#0a0e16"),
}


@dataclass
class RoomUnlocks:
    tier_level: int          # 0..3
    monitors: int            # 1..3
    has_mech_keyboard: bool
    has_coffee_machine: bool
    has_neon_strip: bool
    has_bookshelf: bool
    has_server_rack: bool
    summary: str


def compute_room_unlocks(xp: int, completed_modules: int, chosen_theme: str = "beginner") -> RoomUnlocks:
    """Compute room upgrades from real learning progression (with graceful starter overrides)."""
    level = 0
    if xp >= 300 or completed_modules >= 3:
        level = 1
    if xp >= 900 or completed_modules >= 6:
        level = 2
    if xp >= 2000 or completed_modules >= 12:
        level = 3

    # Also honor unlocked room theme floor
    if chosen_theme == "engineer" and level < 1:
        level = 1
    if chosen_theme == "master" and level < 3:
        level = 3

    monitors = 1 if level == 0 else (2 if level in (1, 2) else 3)
    return RoomUnlocks(
        tier_level=level,
        monitors=monitors,
        has_mech_keyboard=level >= 1,
        has_coffee_machine=level >= 2,
        has_neon_strip=level >= 2,
        has_bookshelf=level >= 2,
        has_server_rack=level >= 3,
        summary={
            0: "Уровень 0: Базовый сетап (1 монитор, лампа, кружка)",
            1: "Уровень 1: Открыт 2-й монитор и мех. клавиатура",
            2: "Уровень 2: Открыты кофемашина, неон и книжная полка",
            3: "Уровень 3: Полный сетап — 3 монитора и серверная стойка!",
        }[level],
    )


def next_time_of_day(current: str) -> str:
    try:
        idx = TIME_ORDER.index(current)
    except ValueError:
        return "morning"
    return TIME_ORDER[(idx + 1) % len(TIME_ORDER)]
