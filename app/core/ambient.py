"""Lightweight synthesized Lo-Fi / Ambient audio loop engine (rain, server hum, soft pad)."""
from __future__ import annotations

import math
import random
import struct
import wave
from pathlib import Path

from PySide6.QtCore import QUrl

from app.config import DATA_DIR

try:
    from PySide6.QtMultimedia import QSoundEffect
    HAS_AUDIO = True
except Exception:
    HAS_AUDIO = False

AMBIENT_DIR = DATA_DIR / "ambient"

TRACKS = [
    ("off", "Выкл"),
    ("rain", "Дождь за окном"),
    ("server", "Гул серверной"),
    ("lofi", "Мягкий эмбиент"),
]


def _write_loop(path: Path, samples: list[float], sr: int = 16000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        out = bytearray()
        for s in samples:
            out.extend(struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767)))
        wf.writeframes(bytes(out))


def _ensure_tracks() -> dict[str, Path]:
    sr = 16000
    dur = 3.0
    n = int(sr * dur)
    paths: dict[str, Path] = {}

    rain_p = AMBIENT_DIR / "rain.wav"
    if not rain_p.exists():
        rng = random.Random(42)
        prev = 0.0
        samples = []
        for i in range(n):
            white = rng.uniform(-1.0, 1.0)
            prev = 0.88 * prev + 0.12 * white  # soft pink-ish rain filter
            samples.append(prev * 0.22)
        _write_loop(rain_p, samples, sr)
    paths["rain"] = rain_p

    srv_p = AMBIENT_DIR / "server.wav"
    if not srv_p.exists():
        samples = [
            0.09 * math.sin(2 * math.pi * 60.0 * i / sr)
            + 0.04 * math.sin(2 * math.pi * 120.0 * i / sr)
            + 0.015 * math.sin(2 * math.pi * 240.0 * i / sr)
            for i in range(n)
        ]
        _write_loop(srv_p, samples, sr)
    paths["server"] = srv_p

    lofi_p = AMBIENT_DIR / "lofi.wav"
    if not lofi_p.exists():
        samples = []
        for i in range(n):
            t = i / sr
            lfo = 0.65 + 0.35 * math.sin(2 * math.pi * t / dur)
            pad = (
                0.08 * math.sin(2 * math.pi * 220.0 * t)
                + 0.06 * math.sin(2 * math.pi * 261.63 * t)
                + 0.05 * math.sin(2 * math.pi * 329.63 * t)
            ) * lfo
            samples.append(pad)
        _write_loop(lofi_p, samples, sr)
    paths["lofi"] = lofi_p
    return paths


class AmbientPlayer:
    def __init__(self) -> None:
        self._effects: dict[str, QSoundEffect] = {}
        self._current: str = "off"
        self._volume: float = 0.35
        self._muted: bool = False
        if HAS_AUDIO:
            try:
                for name, p in _ensure_tracks().items():
                    eff = QSoundEffect()
                    eff.setSource(QUrl.fromLocalFile(str(p)))
                    eff.setLoopCount(QSoundEffect.Loop.Infinite.value)
                    eff.setVolume(self._volume)
                    self._effects[name] = eff
            except Exception:
                self._effects = {}

    def set_track(self, track: str) -> None:
        if track == self._current:
            return
        self.stop()
        self._current = track
        if track != "off" and not self._muted and track in self._effects:
            try:
                self._effects[track].setVolume(self._volume)
                self._effects[track].play()
            except Exception:
                pass

    def set_volume(self, value: float) -> None:
        self._volume = max(0.0, min(1.0, value))
        if self._current in self._effects:
            try:
                self._effects[self._current].setVolume(0.0 if self._muted else self._volume)
            except Exception:
                pass

    def set_muted(self, muted: bool) -> None:
        self._muted = muted
        if self._current in self._effects:
            try:
                self._effects[self._current].setVolume(0.0 if muted else self._volume)
            except Exception:
                pass

    def stop(self) -> None:
        for eff in self._effects.values():
            try:
                eff.stop()
            except Exception:
                pass
