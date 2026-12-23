#!/usr/bin/env python3
"""Generate 5 original, royalty-free loopable WAV soundtrack tracks (pure Python, zero deps)."""
from __future__ import annotations

import array
import math
import random
import wave
from pathlib import Path

SR = 22050
OUT_DIR = Path("/home/atx/.gemini/antigravity/scratch/zero_day_protocol/assets/music")


def _write_wav(path: Path, samples: list[float]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    peak = max((abs(s) for s in samples), default=1.0) or 1.0
    norm = 0.85 / peak
    pcm = array.array("h", (int(max(-1.0, min(1.0, s * norm)) * 32767) for s in samples))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _hz(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _kick(t: float) -> float:
    if t < 0 or t > 0.25:
        return 0.0
    freq = 140.0 * math.exp(-t * 22.0) + 42.0
    return math.sin(2 * math.pi * freq * t) * math.exp(-t * 14.0)


def _snare(t: float, rng: random.Random) -> float:
    if t < 0 or t > 0.16:
        return 0.0
    noise = rng.uniform(-1.0, 1.0) * math.exp(-t * 24.0)
    body = math.sin(2 * math.pi * 185.0 * t) * math.exp(-t * 20.0)
    return 0.72 * noise + 0.35 * body


def _hat(t: float, rng: random.Random) -> float:
    if t < 0 or t > 0.045:
        return 0.0
    return rng.uniform(-1.0, 1.0) * math.exp(-t * 70.0) * 0.26


def gen_synthwave() -> list[float]:
    dur = 10.43  # 4 bars at 92 BPM
    n = int(SR * dur)
    beat = 60.0 / 92.0
    chords = [(57, 60, 64), (53, 57, 60), (55, 59, 62), (52, 55, 59)]  # Am F G Em
    arp = [69, 72, 76, 72, 69, 72, 76, 79]
    out = []
    for i in range(n):
        t = i / SR
        bi = int(t / (beat * 4)) % len(chords)
        pad = sum(math.sin(2 * math.pi * _hz(m) * t) for m in chords[bi]) * 0.12
        bass = math.sin(2 * math.pi * _hz(chords[bi][0] - 12) * t) * 0.22
        step_t = t % (beat * 0.5)
        ai = int(t / (beat * 0.5)) % len(arp)
        lead = math.sin(2 * math.pi * _hz(arp[ai]) * t) * math.exp(-step_t * 6.5) * 0.16
        k = _kick(t % beat) * 0.42
        out.append(pad + bass + lead + k)
    return out


def gen_lofi() -> list[float]:
    rng = random.Random(101)
    dur = 12.31  # 4 bars at 78 BPM
    n = int(SR * dur)
    beat = 60.0 / 78.0
    chords = [(60, 64, 67, 71), (57, 60, 64, 67), (53, 57, 60, 64), (55, 59, 62, 65)]  # Cmaj7 Am7 Fmaj7 G7
    out = []
    for i in range(n):
        t = i / SR
        bi = int(t / (beat * 4)) % len(chords)
        bt = t % (beat * 4)
        env = math.exp(-bt * 0.55) * 0.9 + 0.1
        rhodes = sum(math.sin(2 * math.pi * _hz(m) * t) + 0.25 * math.sin(4 * math.pi * _hz(m) * t) for m in chords[bi]) * 0.08 * env
        crackle = rng.uniform(-1, 1) * 0.015 if rng.random() < 0.04 else rng.uniform(-1, 1) * 0.004
        k = _kick(t % (beat * 2)) * 0.34
        sn = _snare((t - beat) % (beat * 2), rng) * 0.20 if t > beat else 0.0
        out.append(rhodes + crackle + k + sn)
    return out


def gen_old_school_rap() -> list[float]:
    """90 BPM gritty old-school boom-bap hip-hop beat (kick/snare/swung hat + minor jazz stab + sub bass)."""
    rng = random.Random(909)
    beat = 60.0 / 90.0
    dur = beat * 16  # 4 bars = 10.67s seamless loop!
    n = int(SR * dur)
    bass_notes = [45, 45, 48, 43, 41, 41, 43, 40]
    stab_chords = [(57, 60, 64, 67), (55, 59, 62, 65)]
    out = []
    for i in range(n):
        t = i / SR
        bar_pos = t % (beat * 4)
        # Classic boom-bap kick pattern (1, 2.5, 3.75)
        k = 0.0
        for kp in (0.0, beat * 1.5, beat * 2.5, beat * 3.5):
            dt = bar_pos - kp
            if 0.0 <= dt < 0.26:
                k += _kick(dt) * 0.65
        # Punchy backbeat snare on 2 and 4
        sn = 0.0
        for sp in (beat * 1.0, beat * 3.0):
            dt = bar_pos - sp
            if 0.0 <= dt < 0.18:
                sn += _snare(dt, rng) * 0.55
        # Swung eighth-note hi-hats
        ht = 0.0
        step = int(t / (beat * 0.5))
        swing = 0.028 if (step % 2 == 1) else 0.0
        dt_h = (t % (beat * 0.5)) - swing
        if 0.0 <= dt_h < 0.05:
            ht = _hat(dt_h, rng)
        # Deep gritty bassline
        b_idx = int(t / (beat * 2)) % len(bass_notes)
        b_t = t % (beat * 2)
        bf = _hz(bass_notes[b_idx])
        bass = (math.sin(2 * math.pi * bf * t) + 0.35 * math.sin(4 * math.pi * bf * t)) * math.exp(-b_t * 1.9) * 0.34
        # Jazzy minor chord stab on beat 1 of odd bars
        stab = 0.0
        st_pos = t % (beat * 4)
        if st_pos < 0.42:
            sc = stab_chords[int(t / (beat * 4)) % len(stab_chords)]
            stab = sum(math.sin(2 * math.pi * _hz(m) * t) for m in sc) * math.exp(-st_pos * 5.2) * 0.11
        out.append(k + sn + ht + bass + stab)
    return out


def gen_deep_focus() -> list[float]:
    dur = 12.0
    n = int(SR * dur)
    out = []
    for i in range(n):
        t = i / SR
        drone = (
            math.sin(2 * math.pi * 55.0 * t) * 0.22
            + math.sin(2 * math.pi * 110.3 * t) * 0.12
            + math.sin(2 * math.pi * 164.8 * t) * 0.09
        )
        mod = 0.65 + 0.35 * math.sin(2 * math.pi * (t / dur))
        bell_t = t % 2.0
        bell_f = _hz([69, 72, 76, 74, 67, 71][int(t / 2.0) % 6])
        bell = math.sin(2 * math.pi * bell_f * t) * math.exp(-bell_t * 2.2) * 0.12
        out.append(drone * mod + bell)
    return out


def gen_red_alert() -> list[float]:
    rng = random.Random(777)
    beat = 60.0 / 128.0
    dur = beat * 16
    n = int(SR * dur)
    seq = [45, 45, 48, 45, 43, 43, 50, 48]
    out = []
    for i in range(n):
        t = i / SR
        si = int(t / (beat * 0.5)) % len(seq)
        st = t % (beat * 0.5)
        f = _hz(seq[si])
        bass = math.tanh((math.sin(2 * math.pi * f * t) + 0.5 * math.sin(4 * math.pi * f * t)) * 1.4) * math.exp(-st * 6.5) * 0.38
        k = _kick(t % beat) * 0.55
        ht = _hat(t % (beat * 0.5), rng) * 0.8
        pulse = math.sin(2 * math.pi * _hz(seq[si] + 24) * t) * math.exp(-st * 11.0) * 0.14
        out.append(bass + k + ht + pulse)
    return out


def gen_neon_drift() -> list[float]:
    """108 BPM night-drive synthwave cruiser for Neo-District street roaming."""
    rng = random.Random(208)
    beat = 60.0 / 108.0
    dur = beat * 16
    n = int(SR * dur)
    bass_seq = [40, 40, 43, 40, 45, 45, 43, 47]
    lead_seq = [64, 67, 71, 74, 71, 67, 69, 64]
    out = []
    for i in range(n):
        t = i / SR
        bi = int(t / (beat * 2)) % len(bass_seq)
        bt = t % (beat * 0.5)
        bf = _hz(bass_seq[bi])
        bass = (math.sin(2 * math.pi * bf * t) + 0.4 * math.sin(4 * math.pi * bf * t)) * math.exp(-bt * 4.8) * 0.28
        li = int(t / beat) % len(lead_seq)
        lt = t % beat
        lead = math.sin(2 * math.pi * _hz(lead_seq[li]) * t) * math.exp(-lt * 3.2) * 0.14
        k = _kick(t % beat) * 0.48
        sn = _snare((t - beat) % (beat * 2), rng) * 0.32 if t > beat else 0.0
        ht = _hat(t % (beat * 0.5), rng) * 0.65
        out.append(bass + lead + k + sn + ht)
    return out


def gen_street_cypher() -> list[float]:
    """94 BPM dark underground boom-bap hip-hop beat #2 (heavy sub + swung hats + eerie bell)."""
    rng = random.Random(940)
    beat = 60.0 / 94.0
    dur = beat * 16
    n = int(SR * dur)
    bass_notes = [38, 38, 41, 38, 36, 36, 38, 40]
    bells = [62, 65, 69, 64, 60, 62, 67, 64]
    out = []
    for i in range(n):
        t = i / SR
        bar_pos = t % (beat * 4)
        k = 0.0
        for kp in (0.0, beat * 1.25, beat * 2.5, beat * 3.75):
            dt = bar_pos - kp
            if 0.0 <= dt < 0.26:
                k += _kick(dt) * 0.68
        sn = 0.0
        for sp in (beat * 1.0, beat * 3.0):
            dt = bar_pos - sp
            if 0.0 <= dt < 0.18:
                sn += _snare(dt, rng) * 0.58
        step = int(t / (beat * 0.5))
        swing = 0.026 if (step % 2 == 1) else 0.0
        dt_h = (t % (beat * 0.5)) - swing
        ht = _hat(dt_h, rng) * 0.9 if (0.0 <= dt_h < 0.05) else 0.0
        bi = int(t / (beat * 2)) % len(bass_notes)
        b_t = t % (beat * 2)
        bf = _hz(bass_notes[bi])
        bass = math.tanh(math.sin(2 * math.pi * bf * t) * 1.6) * math.exp(-b_t * 2.1) * 0.34
        bell_t = t % (beat * 2)
        bell = math.sin(2 * math.pi * _hz(bells[bi]) * t) * math.exp(-bell_t * 4.5) * 0.10
        out.append(k + sn + ht + bass + bell)
    return out


def gen_rooftop_chill() -> list[float]:
    """72 BPM dreamy midnight rooftop ambient pads + soft pulse."""
    beat = 60.0 / 72.0
    dur = beat * 16
    n = int(SR * dur)
    chords = [(50, 53, 57, 60), (48, 52, 55, 59), (45, 48, 52, 55), (43, 47, 50, 53)]
    out = []
    for i in range(n):
        t = i / SR
        ci = int(t / (beat * 4)) % len(chords)
        ct = t % (beat * 4)
        sw = math.sin(math.pi * min(1.0, ct / (beat * 4)))
        pad = sum(math.sin(2 * math.pi * _hz(m) * t) for m in chords[ci]) * 0.075 * (0.45 + 0.55 * sw)
        sub = math.sin(2 * math.pi * _hz(chords[ci][0] - 12) * t) * 0.16
        arp_t = t % (beat * 1.0)
        ai = int(t / beat) % 4
        chime = math.sin(2 * math.pi * _hz(chords[ci][ai] + 12) * t) * math.exp(-arp_t * 2.8) * 0.09
        out.append(pad + sub + chime)
    return out


def main():
    tracks = [
        ("01_terminal_rain.wav", gen_synthwave),
        ("02_late_night_lofi.wav", gen_lofi),
        ("03_old_school_rap.wav", gen_old_school_rap),
        ("04_deep_focus.wav", gen_deep_focus),
        ("05_red_alert.wav", gen_red_alert),
        ("06_neon_drift.wav", gen_neon_drift),
        ("07_street_cypher.wav", gen_street_cypher),
        ("08_rooftop_chill.wav", gen_rooftop_chill),
    ]
    for fname, fn in tracks:
        p = OUT_DIR / fname
        _write_wav(p, fn())
        print(f"Generated {p.name} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
