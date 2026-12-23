"""Global configuration, palette, difficulty presets and ranks for ZERO-DAY PROTOCOL."""
from __future__ import annotations

from pathlib import Path

from app.core.paths import resource_root, user_data_dir

APP_NAME = "ZERO-DAY PROTOCOL"
APP_SUBTITLE = "Zero-to-Master Edition"
OS_LABEL = "ATX-OS v1.0"

ROOT_DIR = resource_root()
CONTENT_DIR = ROOT_DIR / "content"
ROADMAP_FILE = CONTENT_DIR / "roadmap.json"
MISSIONS_DIR = CONTENT_DIR / "missions"
DATA_DIR = user_data_dir()
DB_PATH = DATA_DIR / "progress.db"
WORKSPACE_ROOT = DATA_DIR / "workspace"

# ATX-OS Dark Cyberpunk Palette
PALETTE = {
    "bg": "#090c10",
    "panel": "#0f141c",
    "panel_alt": "#131a24",
    "border": "#1f2a38",
    "border_bright": "#2c3d52",
    "text": "#e2e8f0",
    "text_muted": "#8b9ab0",
    "green": "#00f59b",     # terminal / success
    "cyan": "#00d2ff",      # theory / code
    "red": "#ff3366",       # error / alert
    "amber": "#ffb800",     # hints / warnings
    "purple": "#a855f7",    # master / exam
}

DIFFICULTY_MODES = {
    "zero": {
        "key": "zero",
        "label": "Zero / Beginner",
        "short": "С нуля",
        "description": "Подробная теория «на пальцах», разбор ошибок на русском, чек-листы и 5 подсказок VEX.",
        "max_hints": 5,
        "xp_multiplier": 1.0,
        "color": PALETTE["green"],
    },
    "bachelor": {
        "key": "bachelor",
        "label": "Bachelor / Standard",
        "short": "Бакалавриат",
        "description": "Короткая теория, стандартные подсказки, реалистичные логи с шумом, автотесты корректности.",
        "max_hints": 2,
        "xp_multiplier": 1.35,
        "color": PALETTE["cyan"],
    },
    "master": {
        "key": "master",
        "label": "Master / Zero-Day",
        "short": "Магистратура",
        "description": "Без подсказок, шумные данные, граничные тесты (edge cases), контроль производительности и качества.",
        "max_hints": 0,
        "xp_multiplier": 1.75,
        "color": PALETTE["red"],
    },
}

RANKS = [
    (0, "INIT // Новичок"),
    (300, "SHELL // Оператор терминала"),
    (900, "SCRIPT // Python-практикант"),
    (1800, "FOUNDATION // Студент CS"),
    (3000, "NET // Сетевой аналитик"),
    (4500, "APPSEC // Инженер безопасности"),
    (6500, "CRYPTO // Криптоаналитик"),
    (9000, "REVERSE // Исследователь бинарных систем"),
    (12000, "MASTER // Архитектор защиты"),
]


def get_rank_for_xp(xp: int) -> tuple[str, int, int]:
    """Return (rank_title, current_threshold, next_threshold)."""
    current_title = RANKS[0][1]
    current_min = 0
    next_min = RANKS[1][0] if len(RANKS) > 1 else 1000
    for idx, (threshold, title) in enumerate(RANKS):
        if xp >= threshold:
            current_title = title
            current_min = threshold
            next_min = RANKS[idx + 1][0] if idx + 1 < len(RANKS) else threshold
        else:
            break
    return current_title, current_min, next_min
