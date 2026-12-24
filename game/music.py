"""Crossfade MusicEngine for ZERO-DAY PROTOCOL (8 royalty-free tracks + auto Red Alert switch)."""
from __future__ import annotations

from pathlib import Path
import pygame

from app.core.paths import resource_path

TRACKS = [
    ("1", "OVERDRIVE (128 BPM Synthwave)", "01_terminal_rain.wav"),
    ("2", "Lo-Fi Bounce (102 BPM Groove)", "02_late_night_lofi.wav"),
    ("3", "Phonk Boom-Bap (112 BPM Rap)", "03_old_school_rap.wav"),
    ("4", "Focus Pulse (120 BPM Techno)", "04_deep_focus.wav"),
    ("5", "Red Alert (142 BPM Attack)", "05_red_alert.wav"),
    ("6", "Neon Drift (132 BPM Outrun)", "06_neon_drift.wav"),
    ("7", "Street Cypher (118 BPM Phonk)", "07_street_cypher.wav"),
    ("8", "Rooftop Wave (116 BPM Synth)", "08_rooftop_chill.wav"),
]


class MusicEngine:
    def __init__(self, initial_volume: float = 0.35) -> None:
        self.volume = max(0.0, min(1.0, initial_volume))
        self.current_idx = 0
        self.prev_chill_idx = 0
        self.playing = False
        self.music_dir = resource_path("assets", "music")
        self.ready = bool(pygame.mixer.get_init())

    def play_track(self, idx: int, fade_ms: int = 700) -> str:
        idx = idx % len(TRACKS)
        tid, title, fname = TRACKS[idx]
        p = self.music_dir / fname
        if not self.ready or not p.exists():
            self.current_idx = idx
            return title
        try:
            pygame.mixer.music.load(str(p))
            pygame.mixer.music.set_volume(self.volume)
            # Alert track (idx 4) loops continuously; normal tracks play ~45-55s then auto-advance!
            pygame.mixer.music.play(loops=-1 if idx == 4 else 3, fade_ms=fade_ms)
            self.current_idx = idx
            if idx != 4:
                self.prev_chill_idx = idx
            self.playing = True
        except Exception:
            pass
        return title

    def tick(self) -> None:
        """Auto-advance playlist when current track finishes (~45-55s per track)."""
        if self.ready and self.playing and self.current_idx != 4:
            try:
                if not pygame.mixer.music.get_busy():
                    self.next_track()
            except Exception:
                pass

    def next_track(self) -> str:
        nxt = (self.current_idx + 1) % len(TRACKS)
        if nxt == 4:
            nxt = 5  # Skip Red Alert in normal rotation
        return self.play_track(nxt)

    def enter_alert(self) -> str:
        if self.current_idx != 4:
            self.prev_chill_idx = self.current_idx
        return self.play_track(4, fade_ms=450)

    def exit_alert(self) -> str:
        return self.play_track(self.prev_chill_idx, fade_ms=900)

    def set_volume(self, pct: int) -> int:
        pct = max(0, min(100, int(pct)))
        self.volume = pct / 100.0
        if self.ready:
            try:
                pygame.mixer.music.set_volume(self.volume)
            except Exception:
                pass
        return pct

    def stop(self) -> None:
        if self.ready:
            try:
                pygame.mixer.music.fadeout(400)
            except Exception:
                pass
        self.playing = False

    def format_status(self) -> list[str]:
        lines = [f"=== ATX-RADIO (Vol: {int(self.volume * 100)}% · {'ON' if self.playing else 'OFF'}) ==="]
        for i, (tid, title, _) in enumerate(TRACKS):
            mark = "►" if (i == self.current_idx and self.playing) else " "
            lines.append(f"  {mark} [{tid}] {title}")
        lines.append("Cmds: music 1..8 | music next | music vol 0..100 | music off")
        return lines
