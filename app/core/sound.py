"""Soft procedural sound effects (synthesized tiny WAV files) with graceful fallback."""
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
    HAS_MULTIMEDIA = True
except Exception:
    HAS_MULTIMEDIA = False

SFX_DIR = DATA_DIR / "sfx"


def _write_wav(path: Path, samples: list[float], sample_rate: int = 22050) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for s in samples:
            val = int(max(-1.0, min(1.0, s)) * 32767)
            frames.extend(struct.pack("<h", val))
        wf.writeframes(bytes(frames))


def _ensure_sfx_files() -> dict[str, Path]:
    sr = 22050
    files: dict[str, Path] = {}

    # 1. Soft mechanical key click
    key_p = SFX_DIR / "key_click.wav"
    if not key_p.exists():
        n = int(sr * 0.03)
        samples = [
            0.16 * math.sin(2 * math.pi * (950 - 500 * i / n) * i / sr) * math.exp(-i / (sr * 0.008))
            for i in range(n)
        ]
        _write_wav(key_p, samples, sr)
    files["key"] = key_p

    # 2. Gentle coffee sip / pop chime
    coffee_p = SFX_DIR / "coffee.wav"
    if not coffee_p.exists():
        n = int(sr * 0.28)
        samples = []
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 8.5)
            freq = 320 + 260 * min(1.0, t / 0.12)
            samples.append(0.18 * math.sin(2 * math.pi * freq * t) * env)
        _write_wav(coffee_p, samples, sr)
    files["coffee"] = coffee_p

    # 3. PC boot warm two-tone chime
    boot_p = SFX_DIR / "pc_boot.wav"
    if not boot_p.exists():
        n = int(sr * 0.45)
        samples = []
        for i in range(n):
            t = i / sr
            f = 440.0 if t < 0.16 else 659.25
            env = math.exp(-((t if t < 0.16 else t - 0.16) * 7.0))
            samples.append(0.15 * math.sin(2 * math.pi * f * t) * env)
        _write_wav(boot_p, samples, sr)
    files["boot"] = boot_p

    # 4. Soft rest / chime
    rest_p = SFX_DIR / "rest.wav"
    if not rest_p.exists():
        n = int(sr * 0.5)
        samples = []
        for i in range(n):
            t = i / sr
            env = math.sin(math.pi * min(1.0, t / 0.5)) * 0.14
            samples.append(env * (math.sin(2 * math.pi * 261.6 * t) + 0.5 * math.sin(2 * math.pi * 392.0 * t)))
        _write_wav(rest_p, samples, sr)
    files["rest"] = rest_p

    return files


class SoundManager:
    """Plays gentle optional synthesized cues; never crashes if audio device is missing."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self._effects: dict[str, QSoundEffect] = {}
        self._last_key_ts = 0.0
        if HAS_MULTIMEDIA:
            try:
                paths = _ensure_sfx_files()
                for name, path in paths.items():
                    eff = QSoundEffect()
                    eff.setSource(QUrl.fromLocalFile(str(path)))
                    eff.setVolume(0.25 if name == "key" else 0.35)
                    self._effects[name] = eff
            except Exception:
                self._effects = {}

    def play(self, name: str) -> None:
        if not self.enabled or name not in self._effects:
            return
        if name == "key":
            now = time.monotonic()
            if now - self._last_key_ts < 0.065:
                return
            self._last_key_ts = now
        try:
            self._effects[name].play()
        except Exception:
            pass
