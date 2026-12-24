"""Native HD 1280x720 60 FPS Pygame engine (no low-res buffer, no blocky upscaling)."""
from __future__ import annotations

import random
import pygame

from app.core.database import Database
from app.core.mission_loader import MissionLoader
from app.core.runner import LabRunner
from game.music import MusicEngine
from game.sfx import SoundEngine
from game.theme import VIRTUAL_H, VIRTUAL_W, build_crt_overlay
from game.ui import LiteI18n


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size")

    def __init__(self, x: float, y: float, vx: float, vy: float, life: float, color: tuple[int, int, int], size: int = 3) -> None:
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size


class GameEngine:
    def __init__(self, window_w: int = VIRTUAL_W, window_h: int = VIRTUAL_H, headless: bool = False) -> None:
        pygame.init()
        pygame.key.set_repeat(320, 42)
        flags = 0 if headless else (pygame.RESIZABLE | pygame.DOUBLEBUF)
        self.screen = pygame.display.set_mode((window_w, window_h), flags)
        pygame.display.set_caption("ZERO-DAY PROTOCOL // ATX-OS HD")
        try:
            from pathlib import Path
            icon_p = Path(__file__).resolve().parent.parent / "assets" / "logo" / "zero_day_logo_64.png"
            if icon_p.exists():
                pygame.display.set_icon(pygame.image.load(str(icon_p)))
        except Exception:
            pass
        self.crt = build_crt_overlay(VIRTUAL_W, VIRTUAL_H)
        self.clock = pygame.time.Clock()
        self.running = True
        self.use_crt = True

        # Shared pure-Python backend
        self.db = Database()
        self.loader = MissionLoader()
        self.runner = LabRunner()
        self.i18n = LiteI18n(self.db.get_setting("language", "ru") or "ru")
        self.sfx = SoundEngine(enabled=bool(self.db.get_character().get("sound_enabled", 1)))
        vol_pct = int(self.db.get_setting("music_volume", "35") or 35)
        self.music = MusicEngine(initial_volume=vol_pct / 100.0)
        if self.sfx.enabled and not headless:
            self.music.play_track(0, fade_ms=600)  # Default vibe: 128 BPM OVERDRIVE Synthwave!

        self.active_mission = self.loader.load_mission(
            self.db.get_profile().get("active_module_id", "m01_files_and_paths")
        ) or self.loader.load_mission("m01_files_and_paths")
        self.active_workspace = self.loader.prepare_workspace(self.active_mission) if self.active_mission else None

        self.scenes: dict[str, object] = {}
        self.current_scene = None
        self._pending_scene: str | None = None
        self._fade_alpha: float = 0.0
        self._fade_dir: int = 0
        self.particles: list[Particle] = []
        self._vsurf: pygame.Surface = pygame.Surface((VIRTUAL_W, VIRTUAL_H), 0, 32)

    def register_scene(self, name: str, scene: object) -> None:
        self.scenes[name] = scene

    def switch_scene(self, name: str, instant: bool = False) -> None:
        if name not in self.scenes:
            return
        if instant or self.current_scene is None:
            self.current_scene = self.scenes[name]
            if hasattr(self.current_scene, "on_enter"):
                self.current_scene.on_enter()
            self._fade_alpha = 0.0
            self._fade_dir = 0
            return
        self._pending_scene = name
        self._fade_dir = 1

    def spawn_sparks(self, x: float, y: float, color: tuple[int, int, int], count: int = 20) -> None:
        for _ in range(count):
            vx = random.uniform(-90, 90)
            vy = random.uniform(-130, -30)
            self.particles.append(Particle(x, y, vx, vy, random.uniform(0.45, 0.95), color, random.choice([2, 3, 4])))

    def window_to_virtual(self, pos: tuple[int, int]) -> tuple[int, int]:
        sw, sh = self.screen.get_size()
        vx = int(pos[0] * VIRTUAL_W / max(1, sw))
        vy = int(pos[1] * VIRTUAL_H / max(1, sh))
        return max(0, min(VIRTUAL_W - 1, vx)), max(0, min(VIRTUAL_H - 1, vy))

    def _handle_scene_error(self, context: str, exc: BaseException) -> None:
        import time
        now = time.monotonic()
        last = getattr(self, "_last_crash_log_ts", 0.0)
        if now - last < 2.0:
            return
        self._last_crash_log_ts = now
        from app.core.safety import log_crash
        lp = log_crash(context, exc)
        sc = self.current_scene
        if sc is not None and hasattr(sc, "toast_text"):
            sc.toast_text = f"ERROR ({type(exc).__name__}) -> {lp.name} (bugreport)"
            sc.toast_timer = 5.0

    def step(self, dt: float) -> None:
        dt = min(0.05, max(0.001, dt))
        if hasattr(self, "music"):
            self.music.tick()
        if self.current_scene is not None:
            try:
                self.current_scene.update(dt)
            except Exception as exc:
                self._handle_scene_error("scene.update", exc)

        alive = []
        for p in self.particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vy += 180.0 * dt
            p.life -= dt
            if p.life > 0:
                alive.append(p)
        self.particles = alive

        if self._fade_dir == 1:
            self._fade_alpha += dt * 780
            if self._fade_alpha >= 255:
                self._fade_alpha = 255
                if self._pending_scene and self._pending_scene in self.scenes:
                    self.current_scene = self.scenes[self._pending_scene]
                    if hasattr(self.current_scene, "on_enter"):
                        self.current_scene.on_enter()
                self._pending_scene = None
                self._fade_dir = -1
        elif self._fade_dir == -1:
            self._fade_alpha -= dt * 780
            if self._fade_alpha <= 0:
                self._fade_alpha = 0
                self._fade_dir = 0

    def render(self) -> None:
        # Always render onto the single persistent 1280x720 surface so small/resized/fullscreen look 100% identical
        sw, sh = self.screen.get_size()
        target = self._vsurf
        target.fill((7, 10, 15))
        if self.current_scene is not None:
            try:
                self.current_scene.draw(target)
            except Exception as exc:
                self._handle_scene_error("scene.draw", exc)

        for p in self.particles:
            pygame.draw.circle(target, p.color, (int(p.x), int(p.y)), p.size)

        if self.use_crt:
            target.blit(self.crt, (0, 0))

        if self._fade_alpha > 1:
            fade = pygame.Surface((VIRTUAL_W, VIRTUAL_H))
            fade.fill((4, 6, 10))
            fade.set_alpha(int(self._fade_alpha))
            target.blit(fade, (0, 0))

        if sw == VIRTUAL_W and sh == VIRTUAL_H:
            self.screen.blit(target, (0, 0))
        else:
            scaled = pygame.transform.smoothscale(target, (sw, sh))
            self.screen.blit(scaled, (0, 0))
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            mpos = self.window_to_virtual(pygame.mouse.get_pos())
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif self.current_scene is not None:
                    try:
                        self.current_scene.handle_event(event, mpos)
                    except Exception as exc:
                        self._handle_scene_error("scene.event", exc)
            self.step(dt)
            self.render()
        self.db.close()
        pygame.quit()
