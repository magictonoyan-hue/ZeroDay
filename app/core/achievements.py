"""Persistent achievements system unlocking live glowing stickers in RoomScene."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AchievementDef:
    id: str
    sticker: str
    title: str
    desc: str


ACHIEVEMENTS: list[AchievementDef] = [
    AchievementDef("first_blood", "1ST", "First Blood", "Complete your first mission or exam"),
    AchievementDef("bug_hunter", "BUG", "Bug Hunter", "Fix a Code Review mini-repository"),
    AchievementDef("defender", "DEF", "Defender", "Stop a live Red vs Blue attack wave"),
    AchievementDef("exam_ace", "EXM", "Exam Ace", "Pass a randomized exam + interview"),
    AchievementDef("dirty_survivor", "DIRT", "Dirty Data Survivor", "Solve a messy enterprise dataset"),
    AchievementDef("portfolio", "PORT", "Portfolio Ready", "Export your GitHub portfolio"),
    AchievementDef("zero_to_master", "Z2M", "Zero-to-Master", "Earn 1000+ XP in ATX-OS"),
]

BY_ID = {a.id: a for a in ACHIEVEMENTS}


def unlock_achievement(db, ach_id: str) -> AchievementDef | None:
    """Persist unlocked achievement in settings table; returns def if newly unlocked."""
    if ach_id not in BY_ID:
        return None
    raw = db.get_setting("achievements_unlocked", "") or ""
    owned = {x for x in raw.split(",") if x}
    if ach_id in owned:
        return None
    owned.add(ach_id)
    db.set_setting("achievements_unlocked", ",".join(sorted(owned)))
    return BY_ID[ach_id]


def list_unlocked(db) -> list[AchievementDef]:
    raw = db.get_setting("achievements_unlocked", "") or ""
    owned = {x for x in raw.split(",") if x}
    return [a for a in ACHIEVEMENTS if a.id in owned]


def format_achievements_report(db) -> list[str]:
    owned = {a.id for a in list_unlocked(db)}
    lines = [f"=== ACHIEVEMENTS ({len(owned)}/{len(ACHIEVEMENTS)}) ==="]
    for a in ACHIEVEMENTS:
        mark = "[★]" if a.id in owned else "[ ]"
        lines.append(f"  {mark} {a.title:<20s} — {a.desc}")
    return lines
