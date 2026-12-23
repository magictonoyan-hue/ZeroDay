"""6-chapter Hacknet-style cyberpunk thriller story arc with branching choices & NPC mail."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StoryChapter:
    idx: int
    sender: str
    subject: str
    body: str
    choice1: str
    choice2: str
    res1: str
    res2: str
    xp_bonus: int = 120
    cr_bonus: int = 90


CHAPTERS: list[StoryChapter] = [
    StoryChapter(
        0, "VEX", "Wake up, operator",
        "Unknown traffic just poked 10.10.0.10 (web.lab). Run 'netscan' and inspect who's knocking.",
        "Report silently to SOC-KIRA", "Trace the source yourself first",
        "SOC-KIRA trusts you more (+Reputation). Keep digging!", "Bold move! VEX likes your initiative (+CR).",
    ),
    StoryChapter(
        1, "SOC-KIRA", "Leak at api.lab",
        "An old backup file surfaced on web.lab. We need you to verify whether auth logs show brute-force.",
        "Seal the endpoint immediately", "Collect full IOC timeline first",
        "Uptime saved! KIRA grants bonus credits.", "Clean forensics! Evidence Board appreciates rigor.",
    ),
    StoryChapter(
        2, "GHOST_0x", "You're watching the wrong node",
        "Don't trust the loud scanner on web.lab. Someone already pivoted to db.lab (10.10.0.30).",
        "Verify GHOST_0x's tip via ssh db.lab", "Ignore and block GHOST_0x",
        "Good instinct — check /var/log on db.lab!", "Strict OPSEC. VEX notes your discipline.",
    ),
    StoryChapter(
        3, "VEX", "Hardening before midnight",
        "The attacker is probing for weak secrets and root containers. Patch the PR in Code Review!",
        "Prioritize SQLi & JWT fixes", "Prioritize Docker & RBAC hardening",
        "Critical web surface locked down!", "Infrastructure blast radius minimized!",
    ),
    StoryChapter(
        4, "SOC-KIRA", "Live wave incoming",
        "Final escalation detected! Run 'attack' and block the source IP before Uptime hits 0%.",
        "Defend aggressively (Firewall drop)", "Defend + prepare Incident Report",
        "Wave repelled cleanly!", "Executive-ready defense — huge reputation boost!",
    ),
    StoryChapter(
        5, "VEX", "PROTOCOL: ZERO — Complete",
        "You stopped the breach and traced vault.lab (10.10.0.99). Run 'export' to seal your portfolio!",
        "Open-source your findings", "Archive quietly for the SOC",
        "The community applauds your defense write-up!", "Vault secured. You earned the title Operator!",
        xp_bonus=300, cr_bonus=250,
    ),
]


def get_story_state(db) -> tuple[int, list[str]]:
    ch = int(db.get_setting("story_chapter", "0") or 0)
    raw = db.get_setting("story_choices", "") or ""
    choices = [x for x in raw.split(",") if x]
    return min(ch, len(CHAPTERS) - 1), choices


def format_story_mail(db) -> list[str]:
    ch_idx, choices = get_story_state(db)
    c = CHAPTERS[ch_idx]
    done_all = len(choices) >= len(CHAPTERS)
    lines = [
        f"=== ATX-MAIL · CHAPTER {ch_idx + 1}/{len(CHAPTERS)} {'[DONE]' if done_all else '[NEW]'} ===",
        f"From: {c.sender}  |  Subject: {c.subject}",
        f"  {c.body[:64]}",
    ]
    if not done_all:
        lines.extend([
            f"  [1] {c.choice1}",
            f"  [2] {c.choice2}",
            "Reply with: story choose 1   OR   story choose 2",
        ])
    else:
        lines.append("Story complete! All chapters archived in ATX-Mail.")
    return lines


def make_story_choice(db, choice_num: int) -> tuple[bool, str, int, int]:
    ch_idx, choices = get_story_state(db)
    if len(choices) >= len(CHAPTERS):
        return False, "All story chapters already completed!", 0, 0
    c = CHAPTERS[ch_idx]
    reply = c.res1 if choice_num == 1 else c.res2
    choices.append(str(choice_num))
    db.set_setting("story_choices", ",".join(choices))
    if ch_idx + 1 < len(CHAPTERS):
        db.set_setting("story_chapter", str(ch_idx + 1))
    return True, reply, c.xp_bonus, c.cr_bonus
