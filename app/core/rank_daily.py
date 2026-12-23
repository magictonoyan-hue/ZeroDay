"""Rank progression, player stats summary, and date-seeded Daily Quests."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date

from app.core.achievements import list_unlocked

RANKS: list[tuple[int, str]] = [
    (0, "Newbie"),
    (300, "Script Kiddie"),
    (800, "Operator"),
    (1600, "SOC Analyst"),
    (3000, "Security Engineer"),
    (5000, "Architect"),
    (8000, "Zero-Day Master"),
]


def get_rank_info(xp: int) -> dict:
    cur_name = RANKS[0][1]
    cur_floor = 0
    nxt_name = ""
    nxt_xp = 0
    for i, (req, name) in enumerate(RANKS):
        if xp >= req:
            cur_name = name
            cur_floor = req
            if i + 1 < len(RANKS):
                nxt_xp, nxt_name = RANKS[i + 1]
            else:
                nxt_xp, nxt_name = req, "MAX"
    span = max(1, nxt_xp - cur_floor)
    pct = 100.0 if nxt_name == "MAX" else min(100.0, round((xp - cur_floor) / span * 100.0, 1))
    return {
        "rank": cur_name,
        "next_rank": nxt_name,
        "next_xp": nxt_xp,
        "pct": pct,
    }


@dataclass(frozen=True)
class DailyQuest:
    day_key: str
    kind: str  # "attack" | "exam" | "dirty" | "portfolio"
    title: str
    hint: str
    reward_xp: int = 300
    reward_cr: int = 150


_DAILY_POOL = [
    ("attack", "Repel 1 Live Red vs Blue Attack", "Run: attack  ->  block <ip> (or click FIREWALL)"),
    ("exam", "Pass a Randomized Exam + Interview", "Run: exam 6  ->  answer <v>  ->  interview <txt>"),
    ("dirty", "Triage a Messy Enterprise Dataset", "Run: dirty auth  ->  dirty check <ip>"),
    ("portfolio", "Export Your GitHub Portfolio", "Run: export"),
]


def get_today_quest() -> DailyQuest:
    day_key = date.today().isoformat()
    idx = int(hashlib.sha256(day_key.encode()).hexdigest(), 16) % len(_DAILY_POOL)
    kind, title, hint = _DAILY_POOL[idx]
    return DailyQuest(day_key=day_key, kind=kind, title=title, hint=hint)


def format_stats_report(db, total_missions: int = 271) -> list[str]:
    xp = int(db.get_profile().get("xp", 0))
    cr = int(db.get_room_state().get("credits", 0))
    prog = db.get_all_progress()
    done = sum(1 for v in prog.values() if v.get("status") == "completed")
    achs = list_unlocked(db)
    rk = get_rank_info(xp)
    filled = int(round(rk["pct"] / 10))
    bar = "█" * filled + "░" * (10 - filled)
    return [
        "=== OPERATOR STATS & RANK ===",
        f"  Rank:     {rk['rank']}  [{bar}] {rk['pct']:.0f}% -> {rk['next_rank']}",
        f"  XP / CR:  {xp} XP  |  {cr} CR",
        f"  Progress: {done}/{total_missions} completed records",
        f"  Stickers: {len(achs)}/7 unlocked ({', '.join(a.sticker for a in achs) or 'none'})",
    ]
