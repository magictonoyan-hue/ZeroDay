#!/usr/bin/env python3
"""Comprehensive headless QA audit for ZERO-DAY PROTOCOL (Pygame client, core, RAG, i18n, 283 missions)."""
from __future__ import annotations

import os
import py_compile
import re
import shutil
import sys
import tempfile
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import pygame
from app.core.arsenal_catalog import TOOLS
from app.core.database import Database
from app.core.mission_loader import MissionLoader
from app.core.story_arc import is_chapter_unlocked, make_story_choice
from app.core.virtual_net import HOSTS
from game.engine import GameEngine
from game.scenes.city_scene import DISTRICT_NAMES, CityScene
from game.scenes.desktop_scene import DesktopScene
from game.scenes.room_scene import RoomScene
from game.scenes.title_scene import TitleScene


def main() -> int:
    issues: list[str] = []
    warnings: list[str] = []
    qa_shots = ROOT / "tests" / "qa_shots"
    qa_shots.mkdir(parents=True, exist_ok=True)

    # 1. Syntax check across all runtime Python files
    py_files = [ROOT / "main.py", ROOT / "main_pygame.py"]
    py_files += sorted((ROOT / "game").rglob("*.py"))
    py_files += sorted((ROOT / "app" / "core").rglob("*.py"))
    for f in py_files:
        try:
            py_compile.compile(str(f), doraise=True)
        except Exception as exc:
            issues.append(f"SYNTAX {f.relative_to(ROOT)}: {exc}")
    print(f"[1] py_compile: {len(py_files)} files checked")

    # 2. Content & 283 missions audit
    ml = MissionLoader()
    stages = [s for t in ml.tiers for s in t.stages]
    mods = [m for s in stages for m in s.modules]
    bad_missions = []
    placeholder_re = re.compile(r"\b(TODO|FIXME|TBD|LOREM IPSUM)\b", re.IGNORECASE)
    for card in mods:
        m = ml.load_mission(card.id)
        if m is None:
            bad_missions.append((card.id, "failed to load"))
            continue
        if not (m.summary and m.summary.strip()):
            bad_missions.append((card.id, "empty summary"))
        if not m.hints:
            bad_missions.append((card.id, "no hints"))
        if not (m.blocks and any(v.strip() for v in m.blocks.values())):
            warnings.append(f"MISSION {card.id}: empty theory blocks")
        txt_blob = " ".join([m.title, m.summary, m.goal_zero, " ".join(m.hints), " ".join((m.blocks or {}).values())])
        if placeholder_re.search(txt_blob):
            bad_missions.append((card.id, "contains TODO/FIXME/TBD placeholder"))
        # Verify verify.py exists
        if not m.verify_script or not Path(m.verify_script).exists():
            bad_missions.append((card.id, "missing verify.py"))
    if bad_missions:
        issues.append(f"MISSIONS BAD ({len(bad_missions)}): {bad_missions[:8]}")
    print(f"[2] Missions audit: {len(stages)} stages, {len(mods)} missions, bad={len(bad_missions)}, warnings={len(warnings)}")

    # 3. Headless fresh DB + all scenes + UI screenshots
    with tempfile.TemporaryDirectory() as td:
        eng = GameEngine(headless=True)
        eng.db = Database(Path(td) / "clean.db")
        ts, rs, cs, ds = TitleScene(eng), RoomScene(eng), CityScene(eng), DesktopScene(eng)
        eng.register_scene("title", ts)
        eng.register_scene("room", rs)
        eng.register_scene("city", cs)
        eng.register_scene("desktop", ds)

        # TitleScene
        eng.switch_scene("title", instant=True)
        eng.step(0.1)
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "01_title_ru.png"))

        # RoomScene
        eng.switch_scene("room", instant=True)
        rs.char_x = 880.0
        rs.bubble = ""
        eng.step(0.1)
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "02_room.png"))

        # CityScene (district 0)
        eng.switch_scene("city", instant=True)
        cs.px, cs.py = 330.0, 564.0
        cs.bubble = ""
        for d in range(len(DISTRICT_NAMES)):
            cs._switch_district(d, "left")
            cs.update(0.1)
            cs.draw(eng._vsurf)
        cs._switch_district(0, "left")
        cs.px, cs.py = 330.0, 564.0
        cs.bubble = ""
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "03_city.png"))

        # DesktopScene — window open/drag/min/close lifecycle
        eng.switch_scene("desktop", instant=True)
        for w in list(ds.windows):
            ds._focus_win(w)
            orig_x, orig_y = w.rect.x, w.rect.y
            w.rect.x += 12
            w.rect.y += 8
            eng.render()
            w.rect.x, w.rect.y = orig_x, orig_y
            w.minimized = True
            eng.render()
            w.minimized = False
            w.visible = False
        ds._get_win("terminal").visible = True

        # Check all desktop icons inside 1280x720 bounds & non-overlapping
        for i, (aid, _, lbl, r) in enumerate(ds.icons):
            if r.left < 0 or r.top < 0 or r.right > 1280 or r.bottom > 676:
                issues.append(f"ICON OOB: {aid} {r}")
            for aid2, _, _, r2 in ds.icons[i + 1:]:
                if r.colliderect(r2):
                    issues.append(f"ICON OVERLAP: {aid} vs {aid2}")

        # Save desktop + netmap screenshot
        ds._get_win("terminal").visible = False
        ds._focus_win(ds._get_win("netmap"))
        ds._get_win("netmap").rect.x = 248
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "04_desktop_netmap.png"))

        # Arsenal window screenshot
        ds._get_win("netmap").visible = False
        ds._focus_win(ds._get_win("arsenal"))
        ds._get_win("arsenal").rect.x = 236
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "05_arsenal.png"))

        # Missions window screenshot
        ds._get_win("arsenal").visible = False
        ds._focus_win(ds._get_win("missions"))
        ds._get_win("missions").rect.x = 236
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "06_missions.png"))

        # Terminal + Guide Split-View screenshot (M01)
        ds._get_win("missions").visible = False
        ds._run_terminal_cmd("start 01")
        for cmd in (
            "help", "basics", "explain cat", "pwd", "ls", "mkdir qa_dir",
            "cd qa_dir", "touch qa.txt", "echo qa_hello > qa.txt",
            "cat qa.txt", "grep qa_hello qa.txt", "cd ..", "rm -r qa_dir",
            "hint", "clear",
        ):
            ds._run_terminal_cmd(cmd)
        ds._run_terminal_cmd("start 01")
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "07_terminal_guide_ru.png"))

        # Test Files <-> Editor roundtrip
        ws = eng.active_workspace
        test_file = ws / "qa_roundtrip.py"
        ds._run_terminal_cmd("echo x=42 > qa_roundtrip.py")
        ds._refresh_files()
        if not any(p.name == "qa_roundtrip.py" for p in ds._file_entries):
            issues.append("FILES: created file qa_roundtrip.py not visible in Files")
        ds._open_file_in_editor(test_file)
        ds.editor_lines.append("print(x)")
        ds.editor_dirty = True
        ds._save_editor_file()
        if "print(x)" not in test_file.read_text(encoding="utf-8"):
            issues.append("EDITOR: saved content did not persist to disk")
        ds._get_win("terminal").visible = False
        ds._get_win("guide").visible = False
        ds._focus_win(ds._get_win("files"))
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "08_files.png"))
        ds._get_win("files").visible = False
        ds._focus_win(ds._get_win("editor"))
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "09_editor.png"))

        # Test Arsenal 21/21 inside Terminal
        ds._get_win("editor").visible = False
        ds._focus_win(ds._get_win("terminal"))
        for t in TOOLS:
            ds.term_lines = []
            ds._run_terminal_cmd(t.sample_cmd)
            joined = "\n".join(ds.term_lines).lower()
            if "command not found" in joined or not ds.term_lines:
                issues.append(f"ARSENAL FAIL: {t.name} ({t.sample_cmd})")

        # Test RU <-> EN switch live
        eng.i18n.lang = "en"
        ds._run_terminal_cmd("start 01")
        eng.render()
        pygame.image.save(eng.screen, str(qa_shots / "10_terminal_guide_en.png"))
        eng.i18n.lang = "ru"

        # Test RAG RU & EN
        rag_stats = ds.rag.get_stats()
        if rag_stats.get("total", 0) < 500:
            issues.append(f"RAG EMPTY/LOW: {rag_stats}")
        for q, lang in (("права доступа", "ru"), ("chmod", "ru"), ("sql injection", "en"), ("permissions", "en")):
            hits = ds.rag.search(q, preferred_lang=lang, limit=3)
            if not hits:
                issues.append(f"RAG NO HITS: '{q}' ({lang})")

        # Test Story gating (Ch1 open -> Ch2 locked -> pass M01 -> Ch2 unlocked)
        assert is_chapter_unlocked(eng.db, 0) == (True, 0)
        assert is_chapter_unlocked(eng.db, 1) == (False, 1)
        assert make_story_choice(eng.db, 1)[0] is True
        assert make_story_choice(eng.db, 1)[0] is False
        ds._run_terminal_cmd("start 01")
        for s in ds._current_steps():
            c = ds._step_cmd(s)
            if c:
                ds._run_terminal_cmd(c)
        ds._run_verify()
        if not ds.verify_ok:
            issues.append(f"M01 VERIFY FAIL: {ds.verify_msg}")
        if not is_chapter_unlocked(eng.db, 1)[0]:
            issues.append("STORY GATE: Ch2 stayed locked after completing M01!")

        # Test resized window (960x540) not pure black!
        eng.screen = pygame.display.set_mode((960, 540))
        eng.render()
        avg = pygame.transform.average_color(eng.screen)
        if avg[0] + avg[1] + avg[2] < 15:
            issues.append(f"RESIZE BLACK SCREEN: {avg}")

        print(f"[3] Scenes/UI/RAG/Arsenal/Story checks done (RAG={rag_stats.get('total')}, tools={len(TOOLS)}, hosts={len(HOSTS)})")

    print(f"\n=== QA SUMMARY ===")
    print(f"ISSUES:   {len(issues)}")
    for it in issues:
        print("  [ISSUE]", it)
    print(f"WARNINGS: {len(warnings)}")
    for w in warnings[:10]:
        print("  [WARN] ", w)
    return 1 if issues else 0


if __name__ == "__main__":
    raise SystemExit(main())
