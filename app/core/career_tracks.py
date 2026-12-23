"""Role-Based Career Tracks engine tracking completion across all 271 missions."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.core.paths import resource_path

ROADMAP_PATH = resource_path("content", "roadmap.json")

CAREER_TRACKS = [
    {
        "id": "soc_analyst",
        "title": "SOC Analyst (Blue Team)",
        "stages": [1, 6, 10, 12, 14],
        "skills": ["Linux logs", "PCAP/Traffic", "YARA/IoC", "SIEM/Sigma", "DFIR & Incident Report"],
    },
    {
        "id": "backend_python",
        "title": "Python / Backend Developer",
        "stages": [1, 2, 3, 4, 7, 14, 15],
        "skills": ["Python", "Algorithms", "Git & SQL", "HTTP API", "Code Review & Performance"],
    },
    {
        "id": "appsec",
        "title": "AppSec Engineer",
        "stages": [2, 4, 7, 8, 13, 15],
        "skills": ["SQLi/XSS/CSRF/SSRF", "JWT/OAuth2", "Applied Crypto", "Security PR Review"],
    },
    {
        "id": "devsecops",
        "title": "DevSecOps / Cloud Security",
        "stages": [1, 4, 6, 11, 14, 15],
        "skills": ["Docker Hardening", "Kubernetes RBAC", "CI/CD Security", "SBOM & IAM"],
    },
]


@dataclass
class TrackProgress:
    track_id: str
    title: str
    done: int
    total: int
    pct: float
    skills: list[str]
    next_mission_id: str = ""
    next_mission_title: str = ""


def _load_stage_modules() -> dict[int, list[dict]]:
    data = json.loads(ROADMAP_PATH.read_text(encoding="utf-8"))
    by_stage: dict[int, list[dict]] = {}
    for tier in data.get("tiers", []):
        for st in tier.get("stages", []):
            by_stage[int(st["id"])] = list(st.get("modules", []))
    return by_stage


def compute_career_progress(all_progress: dict[str, dict]) -> list[TrackProgress]:
    """Compute exact Role-Based completion % from SQLite module_progress rows."""
    by_stage = _load_stage_modules()
    out: list[TrackProgress] = []
    for tr in CAREER_TRACKS:
        mods: list[dict] = []
        for sid in tr["stages"]:
            mods.extend(by_stage.get(sid, []))
        done = 0
        nxt_id = ""
        nxt_title = ""
        for m in mods:
            st = all_progress.get(m["id"], {}).get("status", "")
            if st == "completed":
                done += 1
            elif not nxt_id:
                nxt_id = m["id"]
                nxt_title = m["title"]
        total = len(mods)
        pct = round(done / total * 100.0, 1) if total else 0.0
        out.append(TrackProgress(
            track_id=tr["id"],
            title=tr["title"],
            done=done,
            total=total,
            pct=pct,
            skills=list(tr["skills"]),
            next_mission_id=nxt_id,
            next_mission_title=nxt_title,
        ))
    return out


def format_career_report(all_progress: dict[str, dict]) -> list[str]:
    lines = ["=== CAREER TRACKS (ROLE-BASED PROGRESS) ==="]
    for tp in compute_career_progress(all_progress):
        filled = int(round(tp.pct / 10))
        bar = "█" * filled + "░" * (10 - filled)
        lines.append(f"  {tp.title:<28s} [{bar}] {tp.pct:5.1f}%  ({tp.done}/{tp.total})")
        if tp.next_mission_id:
            lines.append(f"     next: {tp.next_mission_id} — {tp.next_mission_title[:46]}")
    return lines
