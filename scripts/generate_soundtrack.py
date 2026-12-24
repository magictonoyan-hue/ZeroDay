#!/usr/bin/env python3
"""Generate 8 HIGH-ENERGY loopable WAV tracks (108–142 BPM Cyberpunk / Phonk / Outrun / Rap)."""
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
    norm = 0.90 / peak
    pcm = array.array("h", (int(max(-1.0, min(1.0, math.tanh(s * norm * 1.15))) * 32767) for s in samples))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def _hz(midi: int) -> float:
    return 440.0 * (2.0 ** ((midi - 69) / 12.0))


def _saw(f: float, t: float) -> float:
    p = (f * t) % 1.0
    return 2.0 * p - 1.0


def _kick(t: float) -> float:
    if t < 0 or t > 0.28:
        return 0.0
    freq = 165.0 * math.exp(-t * 28.0) + 46.0
    return math.tanh(math.sin(2 * math.pi * freq * t) * 1.8) * math.exp(-t * 11.5)


def _snare(t: float, rng: random.Random) -> float:
    if t < 0 or t > 0.17:
        return 0.0
    noise = rng.uniform(-1.0, 1.0) * math.exp(-t * 22.0)
    body = math.sin(2 * math.pi * 210.0 * t) * math.exp(-t * 22.0)
    return 0.85 * noise + 0.45 * body


def _hat(t: float, rng: random.Random, amp: float = 0.34) -> float:
    if t < 0 or t > 0.045:
        return 0.0
    return rng.uniform(-1.0, 1.0) * math.exp(-t * 78.0) * amp


def _cowbell(f: float, t: float) -> float:
    if t < 0 or t > 0.14:
        return 0.0
    sq1 = 1.0 if math.sin(2 * math.pi * f * t) > 0 else -1.0
    sq2 = 1.0 if math.sin(2 * math.pi * (f * 1.498) * t) > 0 else -1.0
    return (sq1 + sq2) * 0.14 * math.exp(-t * 22.0)


def gen_overdrive() -> list[float]:
    """128 BPM punchy Cyberpunk Synthwave — driving four-on-the-floor + gritty saw bass + hook arp."""
    rng = random.Random(128)
    beat = 60.0 / 128.0
    dur = beat * 16
    n = int(SR * dur)
    bass_roots = [45, 45, 48, 45, 41, 41, 43, 40]  # Am -> C -> F -> G -> E
    arp = [69, 72, 76, 81, 76, 72, 79, 76]
    out = []
    for i in range(n):
        t = i / SR
        bi = int(t / (beat * 2)) % len(bass_roots)
        s16 = t % (beat * 0.5)
        bf = _hz(bass_roots[bi] - 12)
        # Sidechained gritty saw bass
        sc = 1.0 - math.exp(-(t % beat) * 14.0)
        bass = math.tanh((_saw(bf, t) * 0.65 + math.sin(2 * math.pi * bf * t) * 0.8) * 1.4) * (0.45 + 0.55 * sc) * 0.36
        # Catchy bright arp
        ai = int(t / (beat * 0.25)) % len(arp)
        af = _hz(arp[ai])
        lead = (_saw(af, t) * 0.35 + math.sin(2 * math.pi * af * t) * 0.65) * math.exp(-(t % (beat * 0.25)) * 12.0) * 0.22
        k = _kick(t % beat) * 0.72
        sn = _snare((t - beat) % (beat * 2), rng) * 0.58 if t > beat else 0.0
        ht = _hat(t % (beat * 0.25), rng, 0.28)
        out.append(bass + lead + k + sn + ht)
    return out


def gen_lofi_bounce() -> list[float]:
    """102 BPM upbeat future-garage / crisp study groove (NOT sleepy!)."""
    rng = random.Random(102)
    beat = 60.0 / 102.0
    dur = beat * 16
    n = int(SR * dur)
    chords = [(57, 60, 64, 67), (53, 57, 60, 64), (55, 59, 62, 67), (52, 55, 59, 62)]
    out = []
    for i in range(n):
        t = i / SR
        ci = int(t / (beat * 4)) % len(chords)
        ct = t % (beat * 0.5)
        keys = sum(math.sin(2 * math.pi * _hz(m) * t) for m in chords[ci]) * 0.08 * math.exp(-ct * 4.0)
        bass = math.sin(2 * math.pi * _hz(chords[ci][0] - 12) * t) * 0.28
        bar_p = t % (beat * 4)
        k = sum(_kick(bar_p - kp) * 0.65 for kp in (0.0, beat * 1.5, beat * 2.5, beat * 3.5) if 0 <= bar_p - kp < 0.28)
        sn = sum(_snare(bar_p - sp, rng) * 0.48 for sp in (beat, beat * 3) if 0 <= bar_p - sp < 0.17)
        ht = _hat(t % (beat * 0.25), rng, 0.24)
        out.append(keys + bass + k + sn + ht)
    return out


def gen_phonk_rap() -> list[float]:
    """112 BPM hard-hitting Old-School Boom-Bap / Phonk beat (808 kick + cowbell + fast hats)."""
    rng = random.Random(909)
    beat = 60.0 / 112.0
    dur = beat * 16
    n = int(SR * dur)
    bass_notes = [38, 38, 41, 38, 36, 36, 43, 40]
    cb_notes = [62, 65, 69, 65, 62, 67, 65, 64]
    out = []
    for i in range(n):
        t = i / SR
        bar_pos = t % (beat * 4)
        k = sum(_kick(bar_pos - kp) * 0.80 for kp in (0.0, beat * 0.75, beat * 1.5, beat * 2.5, beat * 3.5) if 0 <= bar_pos - kp < 0.28)
        sn = sum(_snare(bar_pos - sp, rng) * 0.68 for sp in (beat * 1.0, beat * 3.0) if 0 <= bar_pos - sp < 0.18)
        ht = _hat(t % (beat * 0.25), rng, 0.34)
        bi = int(t / (beat * 2)) % len(bass_notes)
        bf = _hz(bass_notes[bi])
        bass = math.tanh(math.sin(2 * math.pi * bf * t) * 2.2) * 0.34
        ci = int(t / (beat * 0.5)) % len(cb_notes)
        cb = _cowbell(_hz(cb_notes[ci]), t % (beat * 0.5)) * 0.85
        out.append(k + sn + ht + bass + cb)
    return out


def gen_focus_pulse() -> list[float]:
    """120 BPM clean techno/coding pulse (steady energy for deep work)."""
    rng = random.Random(120)
    beat = 60.0 / 120.0
    dur = beat * 16
    n = int(SR * dur)
    notes = [57, 60, 64, 62, 57, 60, 67, 64]
    out = []
    for i in range(n):
        t = i / SR
        ni = int(t / (beat * 0.5)) % len(notes)
        nt = t % (beat * 0.5)
        lead = math.sin(2 * math.pi * _hz(notes[ni]) * t) * math.exp(-nt * 7.5) * 0.22
        sub = math.sin(2 * math.pi * 55.0 * t) * (0.45 + 0.55 * (1.0 - math.exp(-(t % beat) * 14.0))) * 0.30
        k = _kick(t % beat) * 0.62
        ht = _hat((t + beat * 0.5) % beat, rng, 0.36)
        out.append(lead + sub + k + ht)
    return out


def gen_red_alert() -> list[float]:
    """142 BPM adrenaline industrial attack/boss track."""
    rng = random.Random(777)
    beat = 60.0 / 142.0
    dur = beat * 16
    n = int(SR * dur)
    seq = [45, 45, 48, 45, 43, 43, 50, 48]
    out = []
    for i in range(n):
        t = i / SR
        si = int(t / (beat * 0.5)) % len(seq)
        st = t % (beat * 0.5)
        f = _hz(seq[si])
        bass = math.tanh((_saw(f, t) * 0.8 + math.sin(2 * math.pi * f * t)) * 1.8) * math.exp(-st * 6.0) * 0.44
        k = _kick(t % beat) * 0.78
        sn = _snare((t - beat) % (beat * 2), rng) * 0.62 if t > beat else 0.0
        ht = _hat(t % (beat * 0.25), rng, 0.38)
        siren = math.sin(2 * math.pi * _hz(seq[si] + 24) * t) * math.exp(-st * 9.5) * 0.16
        out.append(bass + k + sn + ht + siren)
    return out


def gen_neon_drift() -> list[float]:
    """132 BPM Outrun night-drive adrenaline track."""
    rng = random.Random(208)
    beat = 60.0 / 132.0
    dur = beat * 16
    n = int(SR * dur)
    bass_seq = [40, 40, 43, 40, 45, 45, 47, 43]
    lead_seq = [64, 67, 71, 74, 76, 74, 71, 67]
    out = []
    for i in range(n):
        t = i / SR
        bi = int(t / (beat * 2)) % len(bass_seq)
        bt = t % (beat * 0.25)
        bf = _hz(bass_seq[bi])
        bass = math.tanh(_saw(bf, t) * 1.5) * math.exp(-bt * 6.5) * 0.32
        li = int(t / (beat * 0.5)) % len(lead_seq)
        lt = t % (beat * 0.5)
        lead = (_saw(_hz(lead_seq[li]), t) * 0.4 + math.sin(2 * math.pi * _hz(lead_seq[li]) * t) * 0.6) * math.exp(-lt * 5.0) * 0.20
        k = _kick(t % beat) * 0.72
        sn = _snare((t - beat) % (beat * 2), rng) * 0.56 if t > beat else 0.0
        ht = _hat(t % (beat * 0.25), rng, 0.32)
        out.append(bass + lead + k + sn + ht)
    return out


def gen_street_cypher() -> list[float]:
    """118 BPM aggressive street-fight hip-hop/phonk beat."""
    rng = random.Random(940)
    beat = 60.0 / 118.0
    dur = beat * 16
    n = int(SR * dur)
    bass_notes = [36, 36, 39, 36, 41, 39, 36, 43]
    cb_notes = [60, 63, 67, 63, 65, 63, 60, 62]
    out = []
    for i in range(n):
        t = i / SR
        bar_pos = t % (beat * 4)
        k = sum(_kick(bar_pos - kp) * 0.82 for kp in (0.0, beat * 0.75, beat * 1.5, beat * 2.5, beat * 3.25) if 0 <= bar_pos - kp < 0.28)
        sn = sum(_snare(bar_pos - sp, rng) * 0.70 for sp in (beat * 1.0, beat * 3.0) if 0 <= bar_pos - sp < 0.18)
        ht = _hat(t % (beat * 0.25), rng, 0.36)
        bi = int(t / (beat * 2)) % len(bass_notes)
        bass = math.tanh(math.sin(2 * math.pi * _hz(bass_notes[bi]) * t) * 2.5) * 0.36
        ci = int(t / (beat * 0.5)) % len(cb_notes)
        cb = _cowbell(_hz(cb_notes[ci]), t % (beat * 0.5)) * 0.90
        out.append(k + sn + ht + bass + cb)
    return out


def gen_rooftop_wave() -> list[float]:
    """116 BPM energetic midnight synth-pop groove."""
    rng = random.Random(516)
    beat = 60.0 / 116.0
    dur = beat * 16
    n = int(SR * dur)
    chords = [(50, 53, 57), (48, 52, 55), (45, 48, 52), (43, 47, 50)]
    out = []
    for i in range(n):
        t = i / SR
        ci = int(t / (beat * 4)) % len(chords)
        ct = t % (beat * 0.5)
        pad = sum(_saw(_hz(m), t) * 0.055 for m in chords[ci]) * (0.4 + 0.6 * math.exp(-ct * 4.5))
        bass = math.sin(2 * math.pi * _hz(chords[ci][0] - 12) * t) * 0.32
        k = _kick(t % beat) * 0.65
        sn = _snare((t - beat) % (beat * 2), rng) * 0.48 if t > beat else 0.0
        ht = _hat(t % (beat * 0.25), rng, 0.28)
        out.append(pad + bass + k + sn + ht)
    return out


def main():
    tracks = [
        ("01_terminal_rain.wav", gen_overdrive),
        ("02_late_night_lofi.wav", gen_lofi_bounce),
        ("03_old_school_rap.wav", gen_phonk_rap),
        ("04_deep_focus.wav", gen_focus_pulse),
        ("05_red_alert.wav", gen_red_alert),
        ("06_neon_drift.wav", gen_neon_drift),
        ("07_street_cypher.wav", gen_street_cypher),
        ("08_rooftop_chill.wav", gen_rooftop_wave),
    ]
    for fname, fn in tracks:
        p = OUT_DIR / fname
        _write_wav(p, fn())
        print(f"Generated {p.name} ({p.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
