"""22-chapter Hacknet-style cyberpunk thriller: PROTOCOL: ZERO (4 Acts, NPC reputation, 3 endings)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class StoryChapter:
    idx: int
    act: int
    sender: str
    subject: str
    body: str
    choice1: str
    choice2: str
    res1: str
    res2: str
    rep1: tuple[str, int]
    rep2: tuple[str, int]
    xp_bonus: int = 60
    cr_bonus: int = 25


CHAPTERS: list[StoryChapter] = [
    # ACT I — THE KNOCK
    StoryChapter(0, 1, "VEX", "Wake up, operator",
        "Unknown packets just poked 10.10.0.10 (web.lab). Someone is mapping the perimeter.",
        "Notify SOC-KIRA immediately", "Trace the banner quietly first",
        "KIRA logs the alert early.", "VEX appreciates your sharp instincts.",
        ("kira", 1), ("vex", 1)),
    StoryChapter(1, 1, "SOC-KIRA", "Strange timing",
        "Three minutes after the scan, an old backup endpoint answered 200 OK on web.lab.",
        "Pull /backup-old offline now", "Dump logs & check who hit it",
        "Endpoint sealed cleanly.", "You captured a crisp attacker IP!",
        ("kira", 1), ("vex", 1)),
    StoryChapter(2, 1, "GHOST_0x", "Wrong node, rookie",
        "A DM arrived from an unsigned handle: 'web.lab is just noise. Look at db.lab.'",
        "Verify GHOST_0x's tip", "Report the handle to KIRA",
        "You found unexpected auth retries on db.lab!", "Strict OPSEC noted.",
        ("ghost", 1), ("kira", 1)),
    StoryChapter(3, 1, "VEX", "First lead",
        "The source uses a rotated cloud range. Your Terminal pipes (|) are your best lens.",
        "Correlate auth.log + access.log", "Run dirty auth drill to sharpen up",
        "Timeline starts taking shape.", "Muscle memory locked in!",
        ("vex", 1), ("vex", 1)),
    StoryChapter(4, 1, "SOC-KIRA", "Boardroom pressure",
        "Executives want to know if customer data leaked. We only have partial logs.",
        "Give a cautious factual briefing", "Delay until full PCAP review",
        "Transparency earns executive trust.", "Deep rigor prevents false alarms.",
        ("kira", 2), ("vex", 1)),
    # ACT II — PIVOT
    StoryChapter(5, 2, "GHOST_0x", "A gift in api.lab",
        "Check your dependencies. One library in api.lab is older than the firewall.",
        "Audit the PR in Code Review", "Ask GHOST_0x why they know",
        "You caught a real SQLi + JWT flaw!", "GHOST_0x: 'Because I built it once.'",
        ("vex", 1), ("ghost", 2)),
    StoryChapter(6, 2, "VEX", "Read the diff",
        "A commit from last month accidentally committed a test token prefix.",
        "Rotate & scan full git history", "Suppress the noisy alert",
        "Secret safely revoked.", "VEX warns: suppressed alerts bite back.",
        ("kira", 1), ("ghost", 1)),
    StoryChapter(7, 2, "SOC-KIRA", "Service account anomaly",
        "svc_web accessed db.lab at 03:00 — it never runs at night.",
        "Revoke excessive DB privileges", "Mirror its traffic to NetMap",
        "Least privilege enforced!", "You spotted a beacon interval.",
        ("kira", 1), ("vex", 1)),
    StoryChapter(8, 2, "GHOST_0x", "The insider theory",
        "'What if nobody broke in? What if someone left the door propped open?'",
        "Audit SUID/cron & PATH env", "Dismiss as distraction",
        "You spotted a world-writable cron!", "KIRA prefers facts over rumors.",
        ("ghost", 1), ("kira", 1)),
    StoryChapter(9, 2, "VEX", "Hardening sprint",
        "Before midnight we lock down every container: non-root, read_only, cap_drop ALL.",
        "Run Docker hardening check", "Focus on web headers & CSP",
        "Containers hardened!", "Browser attack surface shrunk.",
        ("kira", 1), ("vex", 1)),
    StoryChapter(10, 2, "SOC-KIRA", "Silent pivot",
        "Internal DNS queries jumped 400%. Long random subdomains spotted.",
        "Block anomalous DNS labels", "Capture traffic.pcap for DFIR",
        "Exfil channel choked off.", "Golden evidence preserved!",
        ("kira", 1), ("vex", 2)),
    # ACT III — ESCALATION
    StoryChapter(11, 3, "GHOST_0x", "Half-truths",
        "'Check the JWT signing secret on api.lab. Shorter than your coffee break.'",
        "Upgrade secret >= 32 bytes", "Force RS256 + strict aud/exp",
        "HS256 key rotated safely.", "Asymmetric trust enforced!",
        ("vex", 1), ("kira", 2)),
    StoryChapter(12, 3, "VEX", "Cipher audit",
        "Legacy module still hashes tokens with MD5 and compares with ==.",
        "Migrate to SHA-256 + compare_digest", "Flag for next sprint & add test",
        "Timing attack closed today!", "Regression test prevents relapse.",
        ("vex", 2), ("kira", 1)),
    StoryChapter(13, 3, "SOC-KIRA", "Chain of custody",
        "Legal asks for proof our forensic logs were never tampered with.",
        "Publish SHA-256 evidence manifest", "Export full IR timeline report",
        "Integrity cryptographically proven!", "Clear report calms legal team.",
        ("kira", 2), ("vex", 1)),
    StoryChapter(14, 3, "GHOST_0x", "Meet at vault.lab",
        "'If you made it this far, stop defending blind. Run ssh vault.lab.'",
        "Connect & inspect vault.lab", "Warn KIRA before pivoting",
        "You found the hidden breadcrumb.", "Coordinated response logged!",
        ("ghost", 2), ("kira", 1)),
    StoryChapter(15, 3, "VEX", "Red alert incoming",
        "Sensors spike across all subnets. Music's about to get loud, operator.",
        "Launch live defense ('attack')", "Verify firewall rules first",
        "Hold the line! Watch UPTIME!", "Smart pre-check saves seconds.",
        ("kira", 1), ("vex", 1)),
    # ACT IV — PROTOCOL: ZERO
    StoryChapter(16, 4, "SOC-KIRA", "Wave one contained",
        "The scan slowed down. Now they're testing login limits across every host.",
        "Enforce strict rate limiting", "Lock out suspicious IP block",
        "Brute force starved out!", "Network perimeter tight.",
        ("kira", 1), ("vex", 1)),
    StoryChapter(17, 4, "GHOST_0x", "Final confession",
        "'I flagged those bugs months ago and got ignored. So I tested if anyone listened.'",
        "Offer GHOST_0x a legit bounty", "Refer the case to compliance",
        "GHOST_0x agrees to help patch!", "By-the-book closure respected.",
        ("ghost", 3), ("kira", 2)),
    StoryChapter(18, 4, "VEX", "Patch the core",
        "One last Code Review PR stands between us and a clean night.",
        "Close all 6 bugs in cr14", "Double-check Docker & K8s RBAC",
        "Core service battle-tested!", "Cluster locked down tight.",
        ("vex", 2), ("kira", 1)),
    StoryChapter(19, 4, "SOC-KIRA", "Zero-day debrief",
        "Write the final executive summary. Decide who gets full visibility.",
        "Share full transparent post-mortem", "Share sanitized public advisory",
        "Internal engineering levels up!", "Community stays safe too.",
        ("kira", 2), ("vex", 2)),
    StoryChapter(20, 4, "VEX", "Before dawn",
        "Rain is easing up outside. Coffee's still warm. Ready to seal your work?",
        "Export GitHub portfolio ('export')", "Review career tracks ('career')",
        "Your portfolio is ready to ship!", "Next mastery goals locked in.",
        ("vex", 2), ("kira", 1)),
    StoryChapter(21, 4, "VEX", "PROTOCOL: ZERO — Finale",
        "All 22 chapters complete! Your reputation across VEX, KIRA & GHOST_0x decides your ending.",
        "Claim the Defender ending", "Claim the Shadow ending",
        "Ending sealed! Thank you for playing ZERO-DAY PROTOCOL.",
        "Ending sealed! The city sleeps safely — thanks to you.",
        ("kira", 2), ("ghost", 2), xp_bonus=500, cr_bonus=400),
]


def get_reputation(db) -> dict[str, int]:
    return {
        "vex": int(db.get_setting("rep_vex", "0") or 0),
        "kira": int(db.get_setting("rep_kira", "0") or 0),
        "ghost": int(db.get_setting("rep_ghost", "0") or 0),
    }


def get_ending(db) -> str:
    rep = get_reputation(db)
    if rep["ghost"] > rep["kira"] and rep["ghost"] >= rep["vex"]:
        return "ENDING: GREY PHANTOM (You turned a shadow into an ally)"
    if rep["kira"] >= rep["vex"]:
        return "ENDING: IRON GUARDIAN (SOC-KIRA promotes you to Lead Defender)"
    return "ENDING: ARCHITECT OF ZERO (VEX hands you the keys to ATX-OS)"


def get_story_state(db) -> tuple[int, list[str]]:
    ch = int(db.get_setting("story_chapter", "0") or 0)
    raw = db.get_setting("story_choices", "") or ""
    choices = [x for x in raw.split(",") if x]
    return min(ch, len(CHAPTERS) - 1), choices


def get_completed_count(db) -> int:
    try:
        prog = db.get_all_progress()
        return sum(1 for v in prog.values() if isinstance(v, dict) and v.get("status") == "completed")
    except Exception:
        return 0


def is_chapter_unlocked(db, ch_idx: int) -> tuple[bool, int]:
    """Chapter 1 (idx 0) is open from start; each next chapter requires +1 real completed mission."""
    done = get_completed_count(db)
    need = max(0, ch_idx)
    return done >= need, max(0, need - done)


def format_story_mail(db) -> list[str]:
    ch_idx, choices = get_story_state(db)
    c = CHAPTERS[ch_idx]
    rep = get_reputation(db)
    done_all = len(choices) >= len(CHAPTERS)
    unlocked, left = is_chapter_unlocked(db, ch_idx)
    lines = [
        f"=== ATX-MAIL · ACT {c.act} · CH {ch_idx + 1}/{len(CHAPTERS)} {'[DONE]' if done_all else ('[LOCKED]' if not unlocked else '[NEW]')} ===",
        f"From: {c.sender}  |  {c.subject}  (REP V:{rep['vex']} K:{rep['kira']} G:{rep['ghost']})",
    ]
    if done_all:
        lines.append(get_ending(db))
    elif not unlocked:
        lines.append(f"  🔒 Закрыто: пройди ещё {left} миссию (missions -> start 01 -> verify)!")
    else:
        lines.extend([
            f"  {c.body[:64]}",
            f"  [1] {c.choice1}",
            f"  [2] {c.choice2}",
            "Reply: story choose 1  or  story choose 2",
        ])
    return lines


def make_story_choice(db, choice_num: int) -> tuple[bool, str, int, int]:
    ch_idx, choices = get_story_state(db)
    if len(choices) >= len(CHAPTERS):
        return False, get_ending(db), 0, 0
    unlocked, left = is_chapter_unlocked(db, ch_idx)
    if not unlocked:
        return False, f"Закрыто! Пройди ещё {left} миссию в терминале (missions -> start 01 -> verify).", 0, 0
    c = CHAPTERS[ch_idx]
    reply = c.res1 if choice_num == 1 else c.res2
    who, pts = c.rep1 if choice_num == 1 else c.rep2
    cur_rep = int(db.get_setting(f"rep_{who}", "0") or 0)
    db.set_setting(f"rep_{who}", str(cur_rep + pts))
    choices.append(str(choice_num))
    db.set_setting("story_choices", ",".join(choices))
    if ch_idx + 1 < len(CHAPTERS):
        db.set_setting("story_chapter", str(ch_idx + 1))
    else:
        reply = get_ending(db)
    return True, reply, c.xp_bonus, c.cr_bonus
