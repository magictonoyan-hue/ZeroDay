"""Procedural pygame.mixer tactile sound effects with graceful silent fallback."""
from __future__ import annotations

import array
import math
import random
import time
import pygame


def _make_sound(samples: list[float], sr: int = 22050) -> pygame.mixer.Sound | None:
    try:
        arr = array.array("h", (int(max(-1.0, min(1.0, s)) * 32767) for s in samples))
        return pygame.mixer.Sound(buffer=arr.tobytes())
    except Exception:
        return None


class SoundEngine:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._last: dict[str, float] = {}
        self.ready = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
            sr = 22050
            specs = {
                "click": (0.04, lambda t: 0.16 * math.sin(2 * math.pi * 640 * t) * math.exp(-t * 85)),
                "hover": (0.02, lambda t: 0.06 * math.sin(2 * math.pi * 880 * t) * math.exp(-t * 140)),
                "key": (0.025, lambda t: 0.12 * math.sin(2 * math.pi * (960 - 11000 * t) * t) * math.exp(-t * 130)),
                "coffee": (0.20, lambda t: 0.14 * math.sin(2 * math.pi * (340 + 420 * t) * t) * math.exp(-t * 9)),
                "boot": (0.36, lambda t: 0.14 * math.sin(2 * math.pi * (440 if t < 0.15 else 659.25) * t) * math.exp(-((t if t < 0.15 else t - 0.15) * 7))),
                "level_up": (0.48, lambda t: 0.14 * (
                    math.sin(2 * math.pi * 440 * t) * math.exp(-t * 4.5)
                    + (math.sin(2 * math.pi * 554.37 * t) * math.exp(-(t - 0.08) * 4.5) if t > 0.08 else 0.0)
                    + (math.sin(2 * math.pi * 659.25 * t) * math.exp(-(t - 0.16) * 4.0) if t > 0.16 else 0.0)
                )),
                "error": (0.16, lambda t: 0.16 * math.sin(2 * math.pi * 190 * t) * math.exp(-t * 12)),
                "alarm": (0.28, lambda t: 0.12 * math.sin(2 * math.pi * (520 if t < 0.14 else 380) * t) * math.exp(-(t % 0.14) * 6)),
            }
            for name, (dur, fn) in specs.items():
                n = int(sr * dur)
                s = _make_sound([fn(i / sr) for i in range(n)], sr)
                if s is not None:
                    self._sounds[name] = s
            # Procedural soft filtered rain ambient loop (1.2s seamless-ish low-pass noise)
            rain_n = int(sr * 1.2)
            prev = 0.0
            rain_samples = []
            rng = random.Random(42)
            for _ in range(rain_n):
                white = rng.uniform(-1.0, 1.0)
                prev = prev * 0.88 + white * 0.12
                rain_samples.append(prev * 0.055)
            self._rain_sound = _make_sound(rain_samples, sr)
            self._rain_channel: pygame.mixer.Channel | None = None
            self.ambient_on = False
            self.ready = bool(self._sounds)
        except Exception:
            self._rain_sound = None
            self._rain_channel = None
            self.ambient_on = False
            self.ready = False

    def set_enabled(self, flag: bool) -> None:
        self.enabled = bool(flag)
        if not self.enabled:
            self.stop_ambient()

    def start_ambient(self) -> None:
        if not self.enabled or not self.ready or not self._rain_sound:
            return
        try:
            self._rain_channel = self._rain_sound.play(loops=-1)
            self.ambient_on = True
        except Exception:
            self.ambient_on = False

    def stop_ambient(self) -> None:
        try:
            if self._rain_channel:
                self._rain_channel.stop()
        except Exception:
            pass
        self._rain_channel = None
        self.ambient_on = False

    def toggle_ambient(self) -> bool:
        if self.ambient_on:
            self.stop_ambient()
        else:
            self.start_ambient()
        return self.ambient_on

    def play(self, name: str) -> None:
        if not self.enabled or not self.ready or name not in self._sounds:
            return
        now = time.monotonic()
        if now - self._last.get(name, 0.0) < (0.055 if name == "key" else 0.08):
            return
        self._last[name] = now
        try:
            self._sounds[name].play()
        except Exception:
            pass
