"""Data models for ZERO-DAY PROTOCOL."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ModuleCard:
    """Metadata card for one of the 48 modules shown on the Roadmap."""

    id: str
    number: int
    tier: int
    stage: int
    title: str
    summary: str
    xp: int = 100
    kind: str = "terminal"  # terminal | code | hybrid | docker | exam
    language: str = "python"
    implemented: bool = False
    mission_path: str = ""
    docker_image: str = ""
    prerequisites: list[str] = field(default_factory=list)


@dataclass
class StageInfo:
    id: int
    tier: int
    title: str
    subtitle: str
    modules: list[ModuleCard] = field(default_factory=list)


@dataclass
class TierInfo:
    id: int
    title: str
    subtitle: str
    stages: list[StageInfo] = field(default_factory=list)


@dataclass
class Mission:
    """Fully loaded playable mission from mission.yaml."""

    id: str
    number: int
    tier: int
    stage: int
    title: str
    summary: str
    xp: int
    kind: str
    language: str
    target_file: str
    mission_dir: Path
    theory_zero: str
    theory_bachelor: str
    theory_master: str
    diagram_ascii: str
    goal_zero: str
    goal_bachelor: str
    goal_master: str
    checklist: list[str] = field(default_factory=list)
    glossary: list[dict[str, str]] = field(default_factory=list)
    hints: list[str] = field(default_factory=list)
    starter_code: str = ""
    lab_dir: Path | None = None
    verify_script: Path | None = None
    docker_config: dict[str, Any] = field(default_factory=dict)
    blocks: dict[str, str] = field(default_factory=dict)

    def theory_for_mode(self, mode: str) -> str:
        if mode == "master":
            return self.theory_master or self.theory_bachelor or self.theory_zero
        if mode == "bachelor":
            return self.theory_bachelor or self.theory_zero
        return self.theory_zero

    def goal_for_mode(self, mode: str) -> str:
        if mode == "master":
            return self.goal_master or self.goal_bachelor or self.goal_zero
        if mode == "bachelor":
            return self.goal_bachelor or self.goal_zero
        return self.goal_zero


@dataclass
class VerifyCheck:
    name: str
    passed: bool
    message: str


@dataclass
class VerifyResult:
    passed: bool
    score: int
    max_score: int
    checks: list[VerifyCheck] = field(default_factory=list)
    stdout: str = ""
    stderr: str = ""
    raw_error: str = ""
