"""DesktopScene (HD 1280x720): Real Linux-style ATX-OS Desktop with live app interoperability."""
from __future__ import annotations

import re
import subprocess
from datetime import datetime
from pathlib import Path
import pygame

from app.core.career_tracks import format_career_report
from app.core.dirty_data import generate_messy_auth_log, generate_messy_csv, generate_messy_jsonl
from app.core.exam_generator import ExamGenerator
from app.core.live_tools import format_tools_report
from app.core.rag_engine import RagEngine
from app.core.shell_emu import run_emu_command
from game.gfx import (
    build_desktop_wallpaper,
    draw_app_icon,
    draw_corner_ticks,
    draw_game_button,
    draw_glass_window_chrome,
    draw_glow_rect,
    draw_resize_grip,
)
from game.theme import PALETTE, VIRTUAL_H, VIRTUAL_W, get_font
from game.ui import strip_md, wrap_text


class GameWindow:
    """Real OS window: drag title bar, resize corner, minimize, maximize/restore, close."""

    def __init__(self, app_id: str, title: str, tab_label: str, rect: pygame.Rect, min_w: int = 280, min_h: int = 200) -> None:
        self.app_id = app_id
        self.title = title
        self.tab_label = tab_label
        self.rect = rect.copy()
        self.saved_rect = rect.copy()
        self.min_w = min_w
        self.min_h = min_h
        self.visible = False
        self.minimized = False
        self.maximized = False
        self.dragging = False
        self.resizing = False
        self.drag_off = (0, 0)

    def title_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x, self.rect.y, self.rect.w, 32)

    def close_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.right - 28, self.rect.y + 5, 22, 22)

    def max_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.right - 54, self.rect.y + 5, 22, 22)

    def min_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.right - 80, self.rect.y + 5, 22, 22)

    def resize_grip(self) -> pygame.Rect:
        return pygame.Rect(self.rect.right - 16, self.rect.bottom - 16, 16, 16)

    def body_rect(self) -> pygame.Rect:
        return pygame.Rect(self.rect.x + 1, self.rect.y + 32, self.rect.w - 2, self.rect.h - 33)

    def toggle_maximize(self, taskbar_h: int) -> None:
        if self.maximized:
            self.rect = self.saved_rect.copy()
            self.maximized = False
        else:
            self.saved_rect = self.rect.copy()
            self.rect = pygame.Rect(114, 8, VIRTUAL_W - 122, VIRTUAL_H - taskbar_h - 16)
            self.maximized = True


BUILTIN_CMDS = [
    "pwd", "ls", "cd", "cat", "mkdir", "touch", "rm", "cp", "mv",
    "grep", "find", "echo", "chmod", "python3", "clear", "help",
    "missions", "start", "hint", "verify", "check", "notes",
    "exam", "answer", "interview", "tools", "dirty", "career",
]


class DesktopScene:
    TASKBAR_H = 44

    def __init__(self, engine) -> None:
        self.engine = engine
        self._t = 0.0
        self.start_open = False
        self._last_click_ts = 0
        self._last_click_id = ""
        self._wallpaper = build_desktop_wallpaper(VIRTUAL_W, VIRTUAL_H)
        self.rag = RagEngine(engine.db.db_path)
        self.exam_gen = ExamGenerator()
        self.active_exam = None

        # Windows (z-order: last element is topmost/focused)
        self.windows: list[GameWindow] = [
            GameWindow("missions", "Missions · Stage 1", "Missions", pygame.Rect(156, 38, 760, 560)),
            GameWindow("files", "Files · ~/lab", "Files", pygame.Rect(184, 58, 520, 440)),
            GameWindow("editor", "Editor", "Editor", pygame.Rect(420, 74, 620, 480)),
            GameWindow("browser", "Browser · Local Lab", "Browser", pygame.Rect(220, 52, 660, 480)),
            GameWindow("netmap", "NetMap · Corp Lab", "NetMap", pygame.Rect(200, 70, 680, 440)),
            GameWindow("vex", "VEX Notes · Local RAG", "VEX", pygame.Rect(280, 64, 600, 460)),
            GameWindow("guide", "Mission Guide", "Guide", pygame.Rect(838, 20, 424, 628)),
            GameWindow("terminal", ">_  Terminal", "Terminal", pygame.Rect(126, 20, 700, 628)),
        ]
        # Clean initial "jump in and start" desktop: ONLY Terminal open!
        self._get_win("terminal").visible = True

        # Left desktop icon column (double-click to open)
        self.icons = [
            ("terminal", ">_", "Terminal", pygame.Rect(14, 18, 92, 74)),
            ("missions", "◈", "Missions", pygame.Rect(14, 102, 92, 74)),
            ("files", "▣", "Files", pygame.Rect(14, 186, 92, 74)),
            ("editor", "</>", "Editor", pygame.Rect(14, 270, 92, 74)),
            ("browser", "◎", "Browser", pygame.Rect(14, 354, 92, 74)),
            ("netmap", "⬡", "NetMap", pygame.Rect(14, 438, 92, 74)),
            ("vex", "✦", "VEX Notes", pygame.Rect(14, 522, 92, 74)),
        ]

        # Terminal state
        self.cwd: Path = (engine.active_workspace or Path.cwd()).resolve()
        self.term_lines: list[str] = [
            "ATX-OS v2.0 (isolated Linux sandbox)",
            "Type 'missions' to list lessons, 'start 01' to begin, or 'help'.",
            "",
        ]
        self.term_input = ""
        self.term_history: list[str] = []
        self.hist_idx = 0
        self.active_input = "terminal"  # terminal | editor | vex

        # Mission Guide state
        self.step_idx = 0
        self.done_steps: set[int] = set()
        self.hint_open = False
        self.verify_msg = ""
        self.verify_ok = False

        # Editor state (real file backing!)
        self.editor_file: Path | None = None
        self.editor_lines: list[str] = ["# Double-click a file in Files to edit", ""]
        self.editor_dirty = False

        # VEX Local RAG state
        self.vex_query = ""
        self.vex_results: list[str] = ["Type a query and press Enter (e.g. chmod, grep, SQLi, CIDR)."]

        # Browser state (local lab only)
        self.browser_url = "http://web.lab.local/health"
        self.browser_body = [
            "HTTP/1.1 200 OK",
            "Server: nginx/1.24.0 (ATX-Lab)",
            "Content-Type: application/json",
            "",
            '{"status": "ok", "lab": "web.lab.local", "hint": "Try /backup-old"}',
        ]

        # Files click tracking
        self._file_entries: list[Path] = []

    def on_enter(self) -> None:
        if self.engine.active_workspace:
            self.cwd = self.engine.active_workspace.resolve()
        self._refresh_files()

    def _get_win(self, app_id: str) -> GameWindow | None:
        return next((w for w in self.windows if w.app_id == app_id), None)

    def _focus_win(self, w: GameWindow) -> None:
        if w in self.windows:
            self.windows.remove(w)
            self.windows.append(w)
        w.visible = True
        w.minimized = False
        if w.app_id in ("terminal", "editor", "vex"):
            self.active_input = w.app_id
        if w.app_id == "files":
            self._refresh_files()

    def _refresh_files(self) -> None:
        try:
            self._file_entries = sorted(self.cwd.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except Exception:
            self._file_entries = []

    def _open_file_in_editor(self, path: Path) -> None:
        if not path.exists() or path.is_dir():
            return
        self.editor_file = path
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            text = ""
        self.editor_lines = text.splitlines() or [""]
        self.editor_dirty = False
        ew = self._get_win("editor")
        if ew:
            ew.title = f"Editor · {path.name}"
            self._focus_win(ew)

    def _save_editor_file(self) -> None:
        if not self.editor_file:
            return
        self.editor_file.write_text("\n".join(self.editor_lines) + "\n", encoding="utf-8")
        self.editor_dirty = False
        self._refresh_files()
        self.term_lines.append(f"[saved] {self.editor_file.name}")
        self.engine.sfx.play("coffee")

    def _stage1_modules(self):
        return [s for t in self.engine.loader.tiers for s in t.stages if s.id == 1][0].modules

    def _start_mission_by_num(self, num: int) -> None:
        mods = self._stage1_modules()
        if 1 <= num <= len(mods):
            card = mods[num - 1]
            m = self.engine.loader.load_mission(card.id)
            if m:
                self.engine.active_mission = m
                self.engine.active_workspace = self.engine.loader.prepare_workspace(m)
                self.cwd = self.engine.active_workspace.resolve()
                self.step_idx = 0
                self.done_steps.clear()
                self.hint_open = False
                self.verify_msg = ""
                self._refresh_files()
                self.term_lines.extend([
                    f"=== Started M{m.number:02d}: {m.title} ===",
                    f"cd ~/lab/{m.id}",
                    f"Goal: {strip_md(m.checklist[0] if m.checklist else m.summary)[:58]}",
                ])
                # Arrange Terminal + Guide side-by-side cleanly!
                tw = self._get_win("terminal")
                gw = self._get_win("guide")
                if tw and gw:
                    tw.rect = pygame.Rect(126, 20, 696, 628)
                    gw.rect = pygame.Rect(838, 20, 424, 628)
                    self._focus_win(tw)
                    self._focus_win(gw)
                self.engine.sfx.play("boot")
        else:
            self.term_lines.append(f"start: mission {num:02d} not found (use 01..16)")

    def _current_steps(self) -> list[str]:
        m = self.engine.active_mission
        if not m:
            return ["Type 'start 01' in Terminal to begin!"]
        return list(m.checklist) or [m.goal_zero or m.summary]

    def _step_cmd(self, step_text: str) -> str:
        matches = [m.strip() for m in re.findall(r"`([^`]+)`", step_text) if m.strip()]
        if not matches:
            return ""
        # Prefer full command (contains space) over bare filename
        for cand in reversed(matches):
            if " " in cand:
                return cand
        return matches[0]

    def _autocomplete_terminal(self) -> None:
        parts = self.term_input.split()
        if not parts:
            return
        prefix = parts[-1]
        candidates: list[str] = []
        if len(parts) == 1:
            candidates.extend(c for c in BUILTIN_CMDS if c.startswith(prefix))
        try:
            candidates.extend(p.name for p in self.cwd.iterdir() if p.name.startswith(prefix))
        except Exception:
            pass
        if len(candidates) == 1:
            parts[-1] = candidates[0]
            self.term_input = " ".join(parts)
            self.engine.sfx.play("click")
        elif candidates:
            self.term_lines.append("  ".join(sorted(set(candidates))[:8]))

    def _run_terminal_cmd(self, cmd: str) -> None:
        cmd = cmd.strip()
        if not cmd:
            return
        self.term_history.append(cmd)
        self.hist_idx = len(self.term_history)
        self.term_lines.append(f"atx@lab:~$ {cmd}")

        low = cmd.lower()
        if low == "clear":
            self.term_lines = []
            return
        if low == "help":
            self.term_lines.extend([
                "OS cmds: missions | start 01 | hint | verify | notes",
                "Pro:     exam [1-13] | answer <v> | interview <txt>",
                "Labs:    tools | dirty auth|jsonl|csv | career",
                "Shell:   pwd ls cd cat mkdir touch rm cp mv grep find echo chmod python3",
            ])
            return
        if low == "tools":
            self.term_lines.extend(format_tools_report())
            self.term_lines = self.term_lines[-24:]
            return
        if low == "career":
            prog = self.engine.db.get_all_progress()
            self.term_lines.extend(format_career_report(prog))
            self.term_lines = self.term_lines[-24:]
            return
        if low == "exam" or low.startswith("exam "):
            parts = cmd.split()
            stage = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
            stage = max(1, min(13, stage))
            ch = self.exam_gen.generate(stage)
            self.active_exam = ch
            self.term_lines.extend([
                f"=== {ch.title} (seed #{ch.seed}) ===",
                ch.prompt[:66],
                f"Hint: {ch.unit_hint}  |  Use: answer <value>",
            ])
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("answer "):
            if not self.active_exam:
                self.term_lines.append("No active exam. Run: exam 1")
                return
            ans = cmd.split(" ", 1)[1]
            if self.active_exam.check_answer(ans):
                self.term_lines.extend([
                    "[PASS] Correct! Now mini-interview:",
                    self.active_exam.interview_q[:66],
                    "Use: interview <your explanation>",
                ])
                self.engine.sfx.play("level_up")
                self.engine.spawn_sparks(480, 320, PALETTE["green"], 20)
            else:
                self.term_lines.append("[FAIL] Not quite. Try again or run: exam <stage> (new seed)")
                self.engine.sfx.play("error")
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("interview "):
            if not self.active_exam:
                self.term_lines.append("No active exam. Run: exam 1")
                return
            ans = cmd.split(" ", 1)[1]
            ok, hits, total = self.active_exam.check_interview(ans)
            status = "[PASS]" if ok else "[INFO]"
            self.term_lines.extend([
                f"{status} Interview keywords matched: {hits}/{total}",
                self.active_exam.interview_explanation[:66],
            ])
            self.term_lines = self.term_lines[-24:]
            return
        if low == "dirty" or low.startswith("dirty "):
            kind = cmd.split()[1].lower() if len(cmd.split()) > 1 else "auth"
            if kind == "jsonl":
                ds = generate_messy_jsonl(self.cwd)
            elif kind == "csv":
                ds = generate_messy_csv(self.cwd)
            else:
                ds = generate_messy_auth_log(self.cwd)
            self.term_lines.extend([
                f"[OK] Generated {ds.name} ({ds.line_count} lines) in ~/lab/",
                ds.summary[:66],
            ])
            self._refresh_files()
            self.term_lines = self.term_lines[-24:]
            return
        if low == "missions":
            prog = self.engine.db.get_all_progress()
            for m in self._stage1_modules()[:10]:
                ok = "[OK]" if prog.get(m.id, {}).get("status") == "completed" else "[  ]"
                self.term_lines.append(f"{ok} {m.number:02d}  {m.title[:44]}")
            self.term_lines.append("Use: start 01   (or open Missions icon)")
            return
        if low.startswith("start "):
            arg = low.split()[1]
            if arg.isdigit():
                self._start_mission_by_num(int(arg))
            else:
                self.term_lines.append("Usage: start 01")
            return
        if low == "hint":
            m = self.engine.active_mission
            if m and m.hints:
                self.term_lines.append("HINT: " + strip_md(m.hints[min(self.step_idx, len(m.hints) - 1)])[:58])
            else:
                self.term_lines.append("No hints available.")
            return
        if low in ("verify", "check"):
            self._run_verify()
            self.term_lines.append(self.verify_msg)
            return
        if low == "notes":
            self._focus_win(self._get_win("vex"))
            return

        sandbox_root = (self.engine.active_workspace or self.cwd).resolve()
        new_cwd, lines = run_emu_command(cmd, self.cwd, sandbox_root)
        self.cwd = new_cwd
        for ln in lines[:18]:
            self.term_lines.append(ln[:66])
        self._refresh_files()  # Live sync to Files window!

        # Auto-advance Guide step
        steps = self._current_steps()
        if self.step_idx < len(steps):
            sc = self._step_cmd(steps[self.step_idx])
            if sc and low.startswith(sc.split()[0].lower()):
                self.done_steps.add(self.step_idx)
                self.engine.sfx.play("coffee")
                if self.step_idx < len(steps) - 1:
                    self.step_idx += 1
                    self.hint_open = False
        self.term_lines = self.term_lines[-24:]

    def _run_verify(self) -> None:
        m = self.engine.active_mission
        ws = self.engine.active_workspace
        if not m or not ws:
            return
        res = self.engine.runner.verify(m, ws, m.starter_code, "zero")
        self.verify_ok = res.passed
        if res.passed:
            dxp = self.engine.db.record_attempt(
                m.id, "zero", True, res.score, res.max_score, m.xp, 1.0,
                [{"name": c.name, "passed": c.passed, "message": c.message} for c in res.checks],
            )
            self.verify_msg = f"PASS ({res.score}/{res.max_score}) +{dxp} XP"
            self.engine.sfx.play("level_up")
            self.engine.spawn_sparks(1040, 440, PALETTE["green"], 26)
        else:
            self.verify_msg = f"FAIL ({res.score}/{res.max_score})"
            self.engine.sfx.play("error")

    def _run_vex_search(self, query: str) -> None:
        hits = self.rag.search(query, preferred_lang=self.engine.i18n.lang, limit=4)
        if not hits:
            self.vex_results = [f"No RAG matches for '{query}'."]
            return
        out = []
        for h in hits:
            out.append(f"[{h.source_type.upper()}] {h.title}")
            for ln in wrap_text(h.content.replace("\n", " "), get_font(12), 540)[:2]:
                out.append("  " + ln)
            out.append("")
        self.vex_results = out

    def handle_event(self, event: pygame.event.Event, mpos: tuple[int, int]) -> None:
        mx, my = mpos
        if event.type == pygame.KEYDOWN:
            mods = pygame.key.get_mods()
            if event.key == pygame.K_ESCAPE:
                self.engine.switch_scene("room")
                return
            if self.active_input == "terminal":
                if (mods & pygame.KMOD_CTRL) and event.key == pygame.K_l:
                    self.term_lines = []
                elif event.key == pygame.K_UP and self.term_history:
                    self.hist_idx = max(0, self.hist_idx - 1)
                    self.term_input = self.term_history[self.hist_idx]
                elif event.key == pygame.K_DOWN and self.term_history:
                    self.hist_idx = min(len(self.term_history), self.hist_idx + 1)
                    self.term_input = "" if self.hist_idx == len(self.term_history) else self.term_history[self.hist_idx]
                elif event.key == pygame.K_TAB:
                    self._autocomplete_terminal()
                elif event.key == pygame.K_RETURN:
                    cmd = self.term_input
                    self.term_input = ""
                    self._run_terminal_cmd(cmd)
                elif event.key == pygame.K_BACKSPACE:
                    self.term_input = self.term_input[:-1]
                elif event.unicode and ord(event.unicode) >= 32:
                    self.term_input += event.unicode
                    self.engine.sfx.play("key")
                return
            if self.active_input == "editor":
                if (mods & pygame.KMOD_CTRL) and event.key == pygame.K_s:
                    self._save_editor_file()
                elif event.key == pygame.K_RETURN:
                    self.editor_lines.append("")
                    self.editor_dirty = True
                elif event.key == pygame.K_BACKSPACE:
                    if self.editor_lines and self.editor_lines[-1]:
                        self.editor_lines[-1] = self.editor_lines[-1][:-1]
                    elif len(self.editor_lines) > 1:
                        self.editor_lines.pop()
                    self.editor_dirty = True
                elif event.unicode and ord(event.unicode) >= 32:
                    if not self.editor_lines:
                        self.editor_lines.append("")
                    self.editor_lines[-1] += event.unicode
                    self.editor_dirty = True
                    self.engine.sfx.play("key")
                return
            if self.active_input == "vex":
                if event.key == pygame.K_RETURN:
                    q = self.vex_query.strip()
                    self.vex_query = ""
                    if q:
                        self._run_vex_search(q)
                elif event.key == pygame.K_BACKSPACE:
                    self.vex_query = self.vex_query[:-1]
                elif event.unicode and ord(event.unicode) >= 32:
                    self.vex_query += event.unicode
                return

        if event.type == pygame.MOUSEMOTION:
            for w in self.windows:
                if w.dragging:
                    w.rect.x = max(0, min(VIRTUAL_W - 120, mx - w.drag_off[0]))
                    w.rect.y = max(0, min(VIRTUAL_H - self.TASKBAR_H - 36, my - w.drag_off[1]))
                elif w.resizing:
                    w.rect.w = max(w.min_w, min(VIRTUAL_W - w.rect.x, mx - w.rect.x))
                    w.rect.h = max(w.min_h, min(VIRTUAL_H - self.TASKBAR_H - w.rect.y, my - w.rect.y))
            return

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            for w in self.windows:
                w.dragging = False
                w.resizing = False
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            ty = VIRTUAL_H - self.TASKBAR_H
            # Start Menu button
            if pygame.Rect(10, ty + 6, 86, 32).collidepoint(mpos):
                self.start_open = not self.start_open
                self.engine.sfx.play("click")
                return

            if self.start_open:
                menu_items = [
                    ("terminal", ">_  Terminal"), ("missions", "◈  Missions"), ("files", "▣  Files"),
                    ("editor", "</> Editor"), ("browser", "◎  Browser"), ("netmap", "⬡  NetMap"),
                    ("vex", "✦  VEX Notes"), ("room", "⌂  Back to Room"),
                ]
                mr = pygame.Rect(10, ty - (len(menu_items) * 32 + 12), 210, len(menu_items) * 32 + 12)
                if mr.collidepoint(mpos):
                    idx = (my - mr.y - 6) // 32
                    if 0 <= idx < len(menu_items):
                        aid = menu_items[idx][0]
                        self.start_open = False
                        self.engine.sfx.play("click")
                        if aid == "room":
                            self.engine.switch_scene("room")
                        else:
                            self._focus_win(self._get_win(aid))
                    return
                self.start_open = False

            # Language toggle
            if pygame.Rect(VIRTUAL_W - 150, ty + 8, 66, 28).collidepoint(mpos):
                lang = self.engine.i18n.toggle()
                self.engine.db.set_setting("language", lang)
                self.engine.sfx.play("click")
                return

            # Taskbar window buttons
            bx = 106
            for w in self.windows:
                if not w.visible:
                    continue
                wr = pygame.Rect(bx, ty + 6, 108, 32)
                if wr.collidepoint(mpos):
                    self._focus_win(w)
                    self.engine.sfx.play("click")
                    return
                bx += 114

            # Topmost windows hit test
            for w in reversed(self.windows):
                if not w.visible or w.minimized:
                    continue
                if w.close_rect().collidepoint(mpos):
                    w.visible = False
                    self.engine.sfx.play("click")
                    return
                if w.max_rect().collidepoint(mpos):
                    w.toggle_maximize(self.TASKBAR_H)
                    self.engine.sfx.play("click")
                    return
                if w.min_rect().collidepoint(mpos):
                    w.minimized = True
                    self.engine.sfx.play("click")
                    return
                if w.resize_grip().collidepoint(mpos):
                    self._focus_win(w)
                    w.resizing = True
                    return
                if w.title_rect().collidepoint(mpos):
                    self._focus_win(w)
                    w.dragging = True
                    w.drag_off = (mx - w.rect.x, my - w.rect.y)
                    return
                if w.rect.collidepoint(mpos):
                    self._focus_win(w)
                    self._handle_window_click(w, mpos)
                    return

            # Desktop icons (double-click to open!)
            now_ms = pygame.time.get_ticks()
            for app_id, _, _, r in self.icons:
                if r.collidepoint(mpos):
                    if self._last_click_id == app_id and now_ms - self._last_click_ts < 450:
                        self._focus_win(self._get_win(app_id))
                        self.engine.sfx.play("click")
                    self._last_click_id = app_id
                    self._last_click_ts = now_ms
                    return

    def _handle_window_click(self, w: GameWindow, mpos: tuple[int, int]) -> None:
        b = w.body_rect()
        if w.app_id == "guide":
            steps = self._current_steps()
            cmd = self._step_cmd(steps[self.step_idx]) if steps else ""
            if cmd and pygame.Rect(b.x + 18, b.y + 300, b.w - 36, 38).collidepoint(mpos):
                self.term_input = cmd
                self.active_input = "terminal"
                self._focus_win(self._get_win("terminal"))
                self.engine.sfx.play("click")
            elif pygame.Rect(b.x + 18, b.y + 354, b.w - 36, 34).collidepoint(mpos):
                self.hint_open = not self.hint_open
                self.engine.sfx.play("click")
            elif pygame.Rect(b.right - 156, b.bottom - 52, 138, 36).collidepoint(mpos):
                self._run_verify()
            elif pygame.Rect(b.x + 18, b.bottom - 52, 74, 36).collidepoint(mpos) and self.step_idx > 0:
                self.step_idx -= 1
            elif pygame.Rect(b.x + 102, b.bottom - 52, 74, 36).collidepoint(mpos) and self.step_idx < len(steps) - 1:
                self.step_idx += 1
        elif w.app_id == "missions":
            idx = (mpos[1] - (b.y + 52)) // 30
            mods = self._stage1_modules()
            if 0 <= idx < len(mods):
                w.visible = False
                self._start_mission_by_num(idx + 1)
        elif w.app_id == "files":
            idx = (mpos[1] - (b.y + 46)) // 26
            if 0 <= idx < len(self._file_entries):
                entry = self._file_entries[idx]
                if entry.is_dir():
                    self.cwd = entry
                    self._refresh_files()
                else:
                    self._open_file_in_editor(entry)

    def update(self, dt: float) -> None:
        self._t += dt

    def draw(self, surf: pygame.Surface) -> None:
        mpos = pygame.mouse.get_pos()
        # Scale mouse pos only if engine scales window
        win_w, win_h = pygame.display.get_surface().get_size() if pygame.display.get_surface() else (VIRTUAL_W, VIRTUAL_H)
        if win_w > 0 and win_h > 0:
            mpos = (int(mpos[0] * VIRTUAL_W / win_w), int(mpos[1] * VIRTUAL_H / win_h))

        # 1. Atmospheric cached wallpaper
        surf.blit(self._wallpaper, (0, 0))

        # 2. Desktop shortcut icons with bespoke vector art & hover glow
        f11 = get_font(11, bold=True)
        for app_id, _ico, label, r in self.icons:
            hov = r.collidepoint(mpos)
            sel = self._last_click_id == app_id
            if hov or sel:
                bg_s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
                pygame.draw.rect(bg_s, (22, 38, 56, 170 if hov else 115), (0, 0, r.w, r.h), border_radius=10)
                surf.blit(bg_s, r.topleft)
                pygame.draw.rect(surf, PALETTE["cyan"] if hov else PALETTE["border_hi"], r, 1, border_radius=10)
                if hov:
                    draw_corner_ticks(surf, r, PALETTE["cyan"], length=6, thickness=1)
            draw_app_icon(surf, app_id, r.centerx, r.y + 29, size=40, hovered=hov)
            lt_sh = f11.render(label, True, (0, 0, 0))
            lt = f11.render(label, True, PALETTE["cyan"] if hov else PALETTE["text"])
            lx = r.centerx - lt.get_width() // 2
            surf.blit(lt_sh, (lx, r.y + 57))
            surf.blit(lt, (lx, r.y + 56))

        # 3. Floating Windows
        for i, w in enumerate(self.windows):
            if not w.visible or w.minimized:
                continue
            self._draw_window(surf, w, i == len(self.windows) - 1, mpos)

        # 4. Frosted Bottom Taskbar
        ty = VIRTUAL_H - self.TASKBAR_H
        tb_s = pygame.Surface((VIRTUAL_W, self.TASKBAR_H), pygame.SRCALPHA)
        pygame.draw.rect(tb_s, (8, 12, 20, 240), (0, 0, VIRTUAL_W, self.TASKBAR_H))
        pygame.draw.rect(tb_s, (18, 28, 42, 160), (0, 0, VIRTUAL_W, 14))
        surf.blit(tb_s, (0, ty))
        pygame.draw.line(surf, PALETTE["border_hi"], (0, ty), (VIRTUAL_W, ty), 1)
        pygame.draw.line(surf, (0, 210, 255), (0, ty), (180, ty), 1)

        sb = pygame.Rect(10, ty + 6, 90, 32)
        draw_game_button(surf, sb, "▸ ATX", PALETTE["green"], hovered=sb.collidepoint(mpos) or self.start_open, primary=self.start_open, font_size=13)

        bx = 110
        for w in self.windows:
            if not w.visible:
                continue
            wr = pygame.Rect(bx, ty + 6, 110, 32)
            active = w is self.windows[-1] and not w.minimized
            hov = wr.collidepoint(mpos)
            bg_c = (24, 38, 56) if active else ((20, 30, 44) if hov else (13, 19, 29))
            pygame.draw.rect(surf, bg_c, wr, border_radius=6)
            pygame.draw.rect(surf, PALETTE["cyan"] if active else (PALETTE["border_hi"] if hov else PALETTE["border"]), wr, 1, border_radius=6)
            if active:
                pygame.draw.rect(surf, PALETTE["green"], (wr.x + 18, wr.bottom - 3, wr.w - 36, 2), border_radius=1)
            dot_c = PALETTE["green"] if active else PALETTE["dim"]
            pygame.draw.circle(surf, dot_c, (wr.x + 13, wr.centery), 2)
            tl = get_font(12, bold=True).render(w.tab_label, True, PALETTE["text"] if active else PALETTE["muted"])
            surf.blit(tl, (wr.x + 22, wr.centery - tl.get_height() // 2))
            bx += 116

        # Right telemetry tray pill
        tray_r = pygame.Rect(VIRTUAL_W - 328, ty + 6, 318, 32)
        pygame.draw.rect(surf, (12, 18, 28), tray_r, border_radius=6)
        pygame.draw.rect(surf, PALETTE["border"], tray_r, 1, border_radius=6)
        xp = int(self.engine.db.get_profile().get("xp", 0))
        cr = int(self.engine.db.get_room_state().get("credits", 0))
        f12b = get_font(12, bold=True)
        surf.blit(f12b.render(f"{xp} XP", True, PALETTE["green"]), (tray_r.x + 14, ty + 15))
        pygame.draw.line(surf, PALETTE["border"], (tray_r.x + 84, ty + 12), (tray_r.x + 84, ty + 32))
        surf.blit(f12b.render(f"{cr} CR", True, PALETTE["amber"]), (tray_r.x + 98, ty + 15))
        lb = pygame.Rect(VIRTUAL_W - 150, ty + 8, 64, 28)
        draw_game_button(surf, lb, self.engine.i18n.lang.upper(), PALETTE["cyan"], hovered=lb.collidepoint(mpos), font_size=11)
        surf.blit(f12b.render(datetime.now().strftime("%H:%M"), True, PALETTE["text"]), (VIRTUAL_W - 68, ty + 15))

        if self.start_open:
            items = [
                ("terminal", "Terminal"),
                ("missions", "Missions"),
                ("files", "Files"),
                ("editor", "Editor"),
                ("browser", "Browser"),
                ("netmap", "NetMap"),
                ("vex", "VEX Notes"),
                ("room", "Back to Room"),
            ]
            mr = pygame.Rect(10, ty - (len(items) * 38 + 18), 232, len(items) * 38 + 18)
            sh = pygame.Surface((mr.w + 20, mr.h + 20), pygame.SRCALPHA)
            pygame.draw.rect(sh, (0, 0, 0, 140), (10, 12, mr.w, mr.h), border_radius=10)
            surf.blit(sh, (mr.x - 10, mr.y - 10))
            draw_glow_rect(surf, mr, PALETTE["cyan"], radius=10, layers=2, spread=3, max_alpha=24)
            pygame.draw.rect(surf, (11, 16, 25), mr, border_radius=10)
            pygame.draw.rect(surf, PALETTE["cyan"], mr, 1, border_radius=10)
            for idx, (aid, lbl) in enumerate(items):
                row_r = pygame.Rect(mr.x + 8, mr.y + 9 + idx * 38, mr.w - 16, 34)
                if row_r.collidepoint(mpos):
                    pygame.draw.rect(surf, (22, 38, 56), row_r, border_radius=6)
                    pygame.draw.rect(surf, PALETTE["cyan"], row_r, 1, border_radius=6)
                if aid != "room":
                    draw_app_icon(surf, aid, row_r.x + 18, row_r.centery, size=22, hovered=row_r.collidepoint(mpos))
                else:
                    pygame.draw.circle(surf, PALETTE["amber"], (row_r.x + 18, row_r.centery), 7, 1)
                    pygame.draw.circle(surf, PALETTE["amber"], (row_r.x + 18, row_r.centery), 2)
                surf.blit(get_font(13, bold=row_r.collidepoint(mpos)).render(lbl, True, PALETTE["text"]), (row_r.x + 38, row_r.y + 8))

    def _draw_window(self, surf: pygame.Surface, w: GameWindow, focused: bool, mpos: tuple[int, int] = (0, 0)) -> None:
        draw_glass_window_chrome(
            surf, w.rect, w.title, focused,
            w.min_rect(), w.max_rect(), w.close_rect(), mpos,
        )

        b = w.body_rect()
        prev = surf.get_clip()
        surf.set_clip(b)
        if w.app_id == "terminal":
            pygame.draw.rect(surf, PALETTE["term_bg"], b)
            ft = get_font(14)
            for i, ln in enumerate(self.term_lines):
                col = PALETTE["green"]
                if ln.startswith("==="):
                    col = PALETTE["amber"]
                elif ln.startswith("[PASS]"):
                    col = PALETTE["green"]
                elif ln.startswith("[FAIL]") or "error" in ln.lower() or "not found" in ln.lower():
                    col = PALETTE["red"]
                elif ln.startswith("atx@"):
                    col = PALETTE["cyan"]
                surf.blit(ft.render(ln, True, col), (b.x + 14, b.y + 12 + i * 22))
            cur = "▌" if int(self._t * 2) % 2 == 0 and self.active_input == "terminal" else ""
            iy = b.bottom - 34
            pygame.draw.rect(surf, (8, 12, 19), (b.x, iy - 10, b.w, 44))
            pygame.draw.line(surf, PALETTE["border_hi"], (b.x, iy - 10), (b.right, iy - 10))
            surf.blit(ft.render(f"atx@lab:~$ {self.term_input}{cur}", True, PALETTE["cyan"]), (b.x + 14, iy))
        elif w.app_id == "guide":
            self._draw_guide(surf, b, mpos)
        elif w.app_id == "missions":
            self._draw_missions(surf, b)
        elif w.app_id == "files":
            self._draw_files(surf, b)
        elif w.app_id == "editor":
            self._draw_editor(surf, b)
        elif w.app_id == "browser":
            self._draw_browser(surf, b)
        elif w.app_id == "netmap":
            self._draw_netmap(surf, b)
        elif w.app_id == "vex":
            self._draw_vex(surf, b)
        surf.set_clip(prev)

        draw_resize_grip(surf, w.rect, focused)

    def _draw_files(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        surf.blit(get_font(13, bold=True).render(f"Path: {self.cwd}", True, PALETTE["cyan"]), (b.x + 14, b.y + 12))
        pygame.draw.line(surf, PALETTE["border"], (b.x, b.y + 38), (b.right, b.y + 38))
        f13 = get_font(13)
        if not self._file_entries:
            surf.blit(f13.render("(empty folder)", True, PALETTE["muted"]), (b.x + 14, b.y + 52))
        for i, entry in enumerate(self._file_entries[:14]):
            icon = "[DIR] " if entry.is_dir() else "[FILE]"
            col = PALETTE["amber"] if entry.is_dir() else PALETTE["text"]
            surf.blit(f13.render(f"{icon}  {entry.name}", True, col), (b.x + 14, b.y + 50 + i * 26))

    def _draw_editor(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        tag = f"{self.editor_file.name if self.editor_file else 'untitled'}{' *' if self.editor_dirty else ''}   (Ctrl+S save)"
        surf.blit(get_font(12, bold=True).render(tag, True, PALETTE["amber"] if self.editor_dirty else PALETTE["cyan"]), (b.x + 14, b.y + 10))
        pygame.draw.line(surf, PALETTE["border"], (b.x, b.y + 34), (b.right, b.y + 34))
        ft = get_font(14)
        for i, ln in enumerate(self.editor_lines[:18]):
            surf.blit(get_font(12).render(f"{i+1:02d}", True, PALETTE["dim"]), (b.x + 10, b.y + 44 + i * 22))
            surf.blit(ft.render(ln, True, PALETTE["text"]), (b.x + 38, b.y + 44 + i * 22))

    def _draw_browser(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        bar = pygame.Rect(b.x + 14, b.y + 12, b.w - 28, 30)
        pygame.draw.rect(surf, PALETTE["term_bg"], bar, border_radius=4)
        pygame.draw.rect(surf, PALETTE["border_hi"], bar, 1, border_radius=4)
        surf.blit(get_font(13).render(self.browser_url, True, PALETTE["cyan"]), (bar.x + 10, bar.y + 7))
        for i, ln in enumerate(self.browser_body):
            surf.blit(get_font(13).render(ln, True, PALETTE["green"]), (b.x + 14, b.y + 60 + i * 22))

    def _draw_netmap(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        nodes = [
            (b.x + 110, b.y + 180, "BOT / SRC", PALETTE["red"]),
            (b.x + 280, b.y + 180, "FIREWALL", PALETTE["amber"]),
            (b.x + 470, b.y + 110, "web.lab.local", PALETTE["cyan"]),
            (b.x + 470, b.y + 250, "auth-db", PALETTE["green"]),
        ]
        for a, c in ((0, 1), (1, 2), (1, 3)):
            pygame.draw.line(surf, PALETTE["border_hi"], (nodes[a][0], nodes[a][1]), (nodes[c][0], nodes[c][1]), 2)
        for nx, ny, lbl, col in nodes:
            nr = pygame.Rect(nx - 66, ny - 24, 132, 48)
            pygame.draw.rect(surf, PALETTE["panel_alt"], nr, border_radius=6)
            pygame.draw.rect(surf, col, nr, 2, border_radius=6)
            t = get_font(12, bold=True).render(lbl, True, col)
            surf.blit(t, t.get_rect(center=nr.center))

    def _draw_vex(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        ib = pygame.Rect(b.x + 14, b.y + 12, b.w - 28, 32)
        pygame.draw.rect(surf, PALETTE["term_bg"], ib, border_radius=4)
        pygame.draw.rect(surf, PALETTE["cyan"], ib, 1, border_radius=4)
        surf.blit(get_font(13).render(f"Search RAG: {self.vex_query}_", True, PALETTE["text"]), (ib.x + 10, ib.y + 8))
        for i, ln in enumerate(self.vex_results[:16]):
            col = PALETTE["amber"] if ln.startswith("[") else PALETTE["text"]
            surf.blit(get_font(12).render(ln, True, col), (b.x + 14, b.y + 58 + i * 21))

    def _draw_guide(self, surf: pygame.Surface, b: pygame.Rect, mpos: tuple[int, int] = (0, 0)) -> None:
        m = self.engine.active_mission
        if not m:
            return
        steps = self._current_steps()
        done_here = self.step_idx in self.done_steps
        surf.blit(get_font(15, bold=True).render(f"M{m.number:02d}  ·  Шаг {self.step_idx + 1} / {len(steps)}", True, PALETTE["amber"]), (b.x + 18, b.y + 16))
        pb = pygame.Rect(b.x + 18, b.y + 44, b.w - 36, 10)
        pygame.draw.rect(surf, (18, 28, 42), pb, border_radius=5)
        pygame.draw.rect(surf, PALETTE["border"], pb, 1, border_radius=5)
        fw = int(pb.w * len(self.done_steps) / max(1, len(steps)))
        if fw > 0:
            pygame.draw.rect(surf, PALETTE["green"], (pb.x, pb.y, fw, pb.h), border_radius=5)

        raw_why = strip_md((m.blocks.get("simple") if m.blocks else "") or m.summary).strip()
        why = raw_why.split(".")[0] + "." if "." in raw_why else raw_why
        y = b.y + 68
        for ln in wrap_text(why, get_font(13), b.w - 36)[:4]:
            surf.blit(get_font(13).render(ln, True, PALETTE["muted"]), (b.x + 18, y))
            y += 21

        s_box = pygame.Rect(b.x + 14, b.y + 168, b.w - 28, 118)
        pygame.draw.rect(surf, (16, 24, 36), s_box, border_radius=8)
        pygame.draw.rect(surf, PALETTE["green"] if done_here else PALETTE["border_hi"], s_box, 1, border_radius=8)
        draw_corner_ticks(surf, s_box, PALETTE["green"] if done_here else PALETTE["cyan"], length=8, thickness=1)
        surf.blit(get_font(12, bold=True).render("✓ ШАГ ВЫПОЛНЕН" if done_here else "ЧТО СДЕЛАТЬ ПРЯМО СЕЙЧАС", True, PALETTE["green"]), (s_box.x + 14, s_box.y + 12))
        sy = s_box.y + 40
        for ln in wrap_text(strip_md(steps[self.step_idx]), get_font(14), s_box.w - 28)[:3]:
            surf.blit(get_font(14).render(ln, True, PALETTE["text"]), (s_box.x + 14, sy))
            sy += 23

        cmd = self._step_cmd(steps[self.step_idx])
        pr = pygame.Rect(b.x + 18, b.y + 300, b.w - 36, 38)
        draw_game_button(surf, pr, f"▸  Paste: {cmd}" if cmd else "Выполни шаг", PALETTE["cyan"], hovered=pr.collidepoint(mpos), font_size=13)

        hr = pygame.Rect(b.x + 18, b.y + 354, b.w - 36, 34)
        draw_game_button(surf, hr, "▾  Скрыть подсказку" if self.hint_open else "▸  Показать подсказку", PALETTE["amber"], hovered=hr.collidepoint(mpos), font_size=12)
        if self.hint_open and m.hints:
            ht = strip_md(m.hints[min(self.step_idx, len(m.hints) - 1)])
            hy = hr.bottom + 10
            for ln in wrap_text(ht, get_font(13), b.w - 36)[:4]:
                surf.blit(get_font(13).render(ln, True, PALETTE["text"]), (b.x + 18, hy))
                hy += 20

        if self.verify_msg:
            surf.blit(get_font(14, bold=True).render(self.verify_msg, True, PALETTE["green"] if self.verify_ok else PALETTE["red"]), (b.x + 18, b.bottom - 84))

        for r, lbl, acc, prim in (
            (pygame.Rect(b.x + 18, b.bottom - 52, 74, 36), "←", PALETTE["muted"], False),
            (pygame.Rect(b.x + 102, b.bottom - 52, 74, 36), "→", PALETTE["muted"], False),
            (pygame.Rect(b.right - 160, b.bottom - 52, 142, 36), "✓  Проверить", PALETTE["green"], True),
        ):
            draw_game_button(surf, r, lbl, acc, hovered=r.collidepoint(mpos), primary=prim, font_size=12)

    def _draw_missions(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        mods = self._stage1_modules()
        prog = self.engine.db.get_all_progress()
        done_cnt = sum(1 for m in mods if prog.get(m.id, {}).get("status") == "completed")
        surf.blit(get_font(16, bold=True).render(f"Stage 1: Linux & Terminal ({done_cnt}/{len(mods)})", True, PALETTE["cyan"]), (b.x + 18, b.y + 14))
        for i, m in enumerate(mods):
            st = prog.get(m.id, {}).get("status", "unlocked")
            col = PALETTE["green"] if st == "completed" else PALETTE["text"]
            mark = "[✓]" if st == "completed" else "[ ]"
            surf.blit(get_font(14).render(f"{mark} #{m.number:02d}  {m.title}", True, col), (b.x + 18, b.y + 52 + i * 30))
