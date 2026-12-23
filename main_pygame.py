#!/usr/bin/env python3
"""Pygame (640x360 crisp pixel-art) entry point for ZERO-DAY PROTOCOL."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from game.engine import GameEngine
from game.scenes.city_scene import CityScene
from game.scenes.desktop_scene import DesktopScene
from game.scenes.room_scene import RoomScene
from game.scenes.title_scene import TitleScene


def main() -> int:
    engine = GameEngine(1280, 720)
    engine.register_scene("title", TitleScene(engine))
    engine.register_scene("room", RoomScene(engine))
    engine.register_scene("city", CityScene(engine))
    engine.register_scene("desktop", DesktopScene(engine))
    engine.switch_scene("title", instant=True)
    engine.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
