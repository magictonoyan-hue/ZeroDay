"""Procedural tactile SoundFX engine (pure Python WAV synthesis + QSoundEffect)."""
from __future__ import annotations

import math
import struct
import time
import wave
from pathlib import Path

from PySide6.QtCore import QUrl

from app.config import DATA_DIR

try:
    from PySide6.QtMultimedia import QSoundEffect
    HAS_AUDIO = True
except Exception:
    HAS_AUDIO = False

SFX_DIR = DATA_DIR / "sfx_v2"


def _write_wav(path: Path, samples: list[float], sr: int = 22050) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        buf = bytearray()
        for s in samples:
            buf.extend(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)))
        wf.writeframes(bytes(buf))


def _ensure_all() -> dict[str, Path]:
    sr = 22050
    out: dict[str, Path] = {}

    defs = {
        "ui_click": (0.04, lambda t: 0.14 * math.sin(2 * math.pi * 680 * t) * math.exp(-t * 90)),
        "key": (0.025, lambda t: 0.12 * math.sin(2 * math.pi * (920 - 12000 * t) * t) * math.exp(-t * 140)),
        "blip": (0.09, lambda t: 0.15 * math.sin(2 * math.pi * (520 + 1800 * t) * t) * math.exp(-t * 28)),
        "alarm": (0.28, lambda t: 0.18 * math.sin(2 * math.pi * (160 + 25 * math.sin(2 * math.pi * 8 * t)) * t) * math.exp(-t * 4)),
        "error": (0.18, lambda t: 0.16 * math.sin(2 * math.pi * 190 * t) * math.exp(-t * 12)),
        "level_up": (0.55, lambda t: 0.15 * (
            math.sin(2 * math.pi * 440 * t) * math.exp(-t * 4)
            + (math.sin(2 * math.pi * 554.37 * t) * math.exp(-(t - 0.08) * 4) if t > 0.08 else 0.0)
            + (math.sin(2 * math.pi * 659.25 * t) * math.exp(-(t - 0.16) * 3.5) if t > 0.16 else 0.0)
        )),
        "boot": (0.38, lambda t: 0.14 * math.sin(2 * math.pi * (440 if t < 0.15 else 659.25) * t) * math.exp(-((t if t < 0.15 else t - 0.15) * 7))),
        "coffee": (0.22, lambda t: 0.14 * math.sin(2 * math.pi * (340 + 400 * t) * t) * math.exp(-t * 9)),
    }
    for name, (dur, fn) in defs.items():
        p = SFX_DIR / f"{name}.wav"
        if not p.exists():
            n = int(sr * dur)
            _write_wav(p, [fn(i / sr) for i in range(n)], sr)
        out[name] = p
    return out


class SoundFX:
    def __init__(self, enabled: bool = True, volume: float = 0.35) -> None:
        self.enabled = enabled
        self._volume = max(0.0, min(1.0, volume))
        self._effects: dict[str, QSoundEffect] = {}
        self._last_play: dict[str, float] = {}
        if HAS_AUDIO:
            try:
                for name, path in _ensure_all().items():
                    eff = QSoundEffect()
                    eff.setSource(QUrl.fromLocalFile(str(path)))
                    eff.setVolume(self._volume * (0.6 if name == "key" else 1.0))
                    self._effects[name] = eff
            except Exception:
                self._effects = {}

    def set_volume(self, volume: float) -> None:
        self._volume = max(0.0, min(1.0, volume))
        for name, eff in self._effects.items():
            try:
                eff.setVolume(self._volume * (0.6 if name == "key" else 1.0))
            except Exception:
                pass

    def play(self, name: str) -> None:
        if not self.enabled or name not in self._effects:
            return
        now = time.monotonic()
        min_gap = 0.06 if name == "key" else 0.09
        if now - self._last_play.get(name, 0.0) < min_gap:
            return
        self._last_play[name] = now
        try:
            self._effects[name].play()
        except Exception:
            pass
