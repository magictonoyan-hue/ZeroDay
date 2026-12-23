"""Loads the 48-module Roadmap catalog and individual YAML/JSON missions."""
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import yaml

from app.config import MISSIONS_DIR, ROADMAP_FILE, WORKSPACE_ROOT
from app.core.models import Mission, ModuleCard, StageInfo, TierInfo


class MissionLoader:
    def __init__(
        self,
        roadmap_file: Path | None = None,
        missions_dir: Path | None = None,
        workspace_root: Path | None = None,
    ) -> None:
        self.roadmap_file = roadmap_file or ROADMAP_FILE
        self.missions_dir = missions_dir or MISSIONS_DIR
        self.workspace_root = workspace_root or WORKSPACE_ROOT
        self.tiers: list[TierInfo] = []
        self.cards: dict[str, ModuleCard] = {}
        self.reload_roadmap()

    def reload_roadmap(self) -> None:
        data = json.loads(self.roadmap_file.read_text(encoding="utf-8"))
        self.tiers = []
        self.cards = {}
        for t in data.get("tiers", []):
            tier = TierInfo(id=t["id"], title=t["title"], subtitle=t.get("subtitle", ""))
            for s in t.get("stages", []):
                stage = StageInfo(id=s["id"], tier=t["id"], title=s["title"], subtitle=s.get("subtitle", ""))
                for m in s.get("modules", []):
                    mission_path = m.get("mission_path", "")
                    implemented = bool(mission_path and (self.missions_dir / mission_path / "mission.yaml").exists())
                    card = ModuleCard(
                        id=m["id"],
                        number=m["number"],
                        tier=t["id"],
                        stage=s["id"],
                        title=m["title"],
                        summary=m.get("summary", ""),
                        xp=int(m.get("xp", 100)),
                        kind=m.get("kind", "hybrid"),
                        language=m.get("language", "python"),
                        implemented=implemented,
                        mission_path=mission_path,
                        docker_image=m.get("docker_image", ""),
                        prerequisites=list(m.get("prerequisites", [])),
                    )
                    stage.modules.append(card)
                    self.cards[card.id] = card
                tier.stages.append(stage)
            self.tiers.append(tier)

    def get_card(self, module_id: str) -> ModuleCard | None:
        return self.cards.get(module_id)

    def get_all_cards(self) -> list[ModuleCard]:
        return sorted(self.cards.values(), key=lambda c: c.number)

    def load_mission(self, module_id: str) -> Mission | None:
        card = self.cards.get(module_id)
        if not card or not card.implemented:
            return None
        mission_dir = self.missions_dir / card.mission_path
        yaml_file = mission_dir / "mission.yaml"
        if not yaml_file.exists():
            return None
        raw: dict[str, Any] = yaml.safe_load(yaml_file.read_text(encoding="utf-8")) or {}

        theory = raw.get("theory", {})
        goals = raw.get("goal", {})
        lab_dir = mission_dir / "lab"
        verify_script = mission_dir / "verify.py"

        return Mission(
            id=raw.get("id", card.id),
            number=int(raw.get("number", card.number)),
            tier=int(raw.get("tier", card.tier)),
            stage=int(raw.get("stage", card.stage)),
            title=raw.get("title", card.title),
            summary=raw.get("summary", card.summary),
            xp=int(raw.get("xp", card.xp)),
            kind=raw.get("kind", card.kind),
            language=raw.get("language", card.language),
            target_file=raw.get("target_file", "solution.py"),
            mission_dir=mission_dir,
            theory_zero=str(theory.get("zero", "")),
            theory_bachelor=str(theory.get("bachelor", "")),
            theory_master=str(theory.get("master", "")),
            diagram_ascii=str(raw.get("diagram", "")),
            goal_zero=str(goals.get("zero", "")),
            goal_bachelor=str(goals.get("bachelor", "")),
            goal_master=str(goals.get("master", "")),
            checklist=list(raw.get("checklist", [])),
            glossary=list(raw.get("glossary", [])),
            hints=list(raw.get("hints", [])),
            starter_code=str(raw.get("starter_code", "")),
            lab_dir=lab_dir if lab_dir.exists() else None,
            verify_script=verify_script if verify_script.exists() else None,
            docker_config=dict(raw.get("docker", {})),
            blocks=dict(raw.get("blocks", {})),
        )

    def prepare_workspace(self, mission: Mission, reset: bool = False) -> Path:
        """Create an isolated workspace directory for the mission and copy lab files."""
        ws = self.workspace_root / mission.id
        if reset and ws.exists():
            shutil.rmtree(ws)
        if not ws.exists():
            ws.mkdir(parents=True, exist_ok=True)
            if mission.lab_dir and mission.lab_dir.exists():
                for item in mission.lab_dir.iterdir():
                    dest = ws / item.name
                    if item.is_dir():
                        shutil.copytree(item, dest, dirs_exist_ok=True)
                    else:
                        shutil.copy2(item, dest)
        # Ensure starter target file exists if not already created
        if mission.target_file:
            target = ws / mission.target_file
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(mission.starter_code, encoding="utf-8")
        return ws
