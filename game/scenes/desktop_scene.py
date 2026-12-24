"""DesktopScene (HD 1280x720): Full native ATX-OS Desktop with all 271 missions, real Editor, 4-tab Guide & live labs."""
from __future__ import annotations

import random
import re
from datetime import datetime
from pathlib import Path
import pygame

from app.core.achievements import format_achievements_report, unlock_achievement
from app.core.career_tracks import format_career_report
from app.core.dirty_data import DirtyDataset, generate_messy_auth_log, generate_messy_csv, generate_messy_jsonl
from app.core.docker_lab import docker_lab_down, docker_lab_status, docker_lab_up
from app.core.exam_generator import ExamGenerator
from app.core.live_tools import compile_and_run_c, format_tools_report
from app.core.portfolio_export import export_github_portfolio
from app.core.rag_engine import RagEngine
from app.core.rank_daily import format_stats_report, get_rank_info, get_today_quest
from app.core.shop import ITEMS as SHOP_ITEMS, buy_item, format_shop_report, get_owned_items
from app.core.story_arc import CHAPTERS as STORY_CHAPTERS, format_story_mail, get_story_state, make_story_choice
from app.core.virtual_net import find_host, format_netscan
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

    def __init__(self, app_id: str, title: str, tab_label: str, rect: pygame.Rect, min_w: int = 300, min_h: int = 220) -> None:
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
    "exam", "answer", "interview", "tools", "dirty", "career", "difficulty",
    "attack", "block", "ask", "export", "achievements", "sound",
    "stats", "rank", "daily",
    "story", "mail", "shop", "buy", "outfit", "netscan", "ssh", "exit", "dockerlab", "music",
]

LOCAL_PAGES = {
    "http://web.lab.local/health": [
        "HTTP/1.1 200 OK",
        "Server: nginx/1.24.0 (ATX-Lab)",
        "Content-Type: application/json",
        "X-Content-Type-Options: nosniff",
        "",
        '{"status": "ok", "lab": "web.lab.local"}',
        "Try: /robots.txt  /backup-old  /admin",
    ],
    "http://web.lab.local/robots.txt": [
        "HTTP/1.1 200 OK",
        "Content-Type: text/plain",
        "",
        "User-agent: *",
        "Disallow: /admin",
        "Disallow: /backup-old",
    ],
    "http://web.lab.local/backup-old": [
        "HTTP/1.1 200 OK",
        "Content-Type: text/plain",
        "",
        "# Old backup config note (simulated lab):",
        "FLAG{check_robots_and_backups}",
        "Tip: never leave backup files inside web root!",
    ],
    "http://web.lab.local/admin": [
        "HTTP/1.1 403 Forbidden",
        "Content-Type: application/json",
        "",
        '{"error": "authentication required"}',
    ],
}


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
        if sum(self.rag.get_stats().values()) == 0:
            self.rag.reindex_all(engine.loader)
        self.exam_gen = ExamGenerator()
        self.active_exam = None
        self.active_dirty: DirtyDataset | None = None
        from app.core.blitz import HackerBlitz
        self.blitz = HackerBlitz()
        self.difficulty = engine.db.get_setting("difficulty", "zero") or "zero"
        if self.difficulty not in ("zero", "bachelor", "master"):
            self.difficulty = "zero"

        # Windows (z-order: last element is topmost/focused)
        self.windows: list[GameWindow] = [
            GameWindow("missions", "Missions · All 16 Stages (283)", "Missions", pygame.Rect(146, 26, 780, 590)),
            GameWindow("files", "Files · ~/lab", "Files", pygame.Rect(174, 48, 540, 470)),
            GameWindow("editor", "Editor", "Editor", pygame.Rect(126, 20, 696, 628)),
            GameWindow("browser", "Browser · Local Lab", "Browser", pygame.Rect(210, 44, 680, 490)),
            GameWindow("netmap", "NetMap · Corp Lab", "NetMap", pygame.Rect(190, 58, 700, 450)),
            GameWindow("vex", "VEX Notes · Local RAG", "VEX", pygame.Rect(270, 54, 620, 480)),
            GameWindow("shop", "ATX-Shop · Upgrades", "Shop", pygame.Rect(220, 46, 660, 510)),
            GameWindow("mail", "ATX-Mail · PROTOCOL: ZERO", "Mail", pygame.Rect(240, 62, 640, 430)),
            GameWindow("arsenal", "Arsenal · 21 Security Tools", "Arsenal", pygame.Rect(164, 34, 820, 560)),
            GameWindow("guide", "Mission Guide", "Guide", pygame.Rect(838, 20, 424, 628)),
            GameWindow("terminal", ">_  Terminal", "Terminal", pygame.Rect(126, 20, 696, 628)),
        ]
        self._get_win("terminal").visible = True
        self.arsenal_idx = 0
        self.arsenal_scroll = 0

        # 2 full desktop icon columns (real Kali/ATX-OS workstation feel!)
        self.icons = [
            ("terminal", ">_", "Terminal", pygame.Rect(14, 18, 92, 74)),
            ("missions", "◈", "Missions", pygame.Rect(14, 102, 92, 74)),
            ("files", "▣", "Files", pygame.Rect(14, 186, 92, 74)),
            ("editor", "</>", "Editor", pygame.Rect(14, 270, 92, 74)),
            ("browser", "◎", "Browser", pygame.Rect(14, 354, 92, 74)),
            ("netmap", "⬡", "NetMap", pygame.Rect(14, 438, 92, 74)),
            ("vex", "✦", "VEX Notes", pygame.Rect(14, 522, 92, 74)),
            ("arsenal", "⚔", "Arsenal", pygame.Rect(114, 18, 92, 74)),
            ("shop", "◆", "ATX-Shop", pygame.Rect(114, 102, 92, 74)),
            ("mail", "✉", "ATX-Mail", pygame.Rect(114, 186, 92, 74)),
            ("blitz", "⚡", "Blitz", pygame.Rect(114, 270, 92, 74)),
            ("attack", "!", "Attack", pygame.Rect(114, 354, 92, 74)),
            ("radio", "♪", "Radio", pygame.Rect(114, 438, 92, 74)),
            ("city", "▸", "Street", pygame.Rect(114, 522, 92, 74)),
        ]

        # Missions browser state (ALL 15 stages, scrollable!)
        self.stage_idx = 0
        self.missions_scroll = 0

        # Terminal state
        self.cwd: Path = (engine.active_workspace or Path.cwd()).resolve()
        self.term_lines: list[str] = [
            f"ATX-OS v9.0 (283 missions · diff: {self.difficulty})",
            "Try: basics | blitz | missions | start 01 | netscan | tools | music",
            "",
        ]
        self.term_input = ""
        self.term_history: list[str] = []
        self.hist_idx = 0
        self.active_input = "terminal"  # terminal | editor | vex | browser

        # Mission Guide state (4 tabs: step | theory | example | life)
        self.guide_tab = "step"
        self.step_idx = 0
        self.done_steps: set[int] = set()
        self.hint_open = False
        self.verify_msg = ""
        self.verify_ok = False

        # Editor state (real cursor + Undo + h/v scroll + Run!)
        self.editor_file: Path | None = None
        self.editor_lines: list[str] = ["# Double-click a file in Files or start a code mission", ""]
        self.ed_row = 0
        self.ed_col = 0
        self.ed_scroll = 0
        self.ed_hscroll = 0
        self.ed_undo: list[tuple[list[str], int, int]] = []
        self.editor_dirty = False

        # VEX Local RAG state
        self.vex_query = ""
        self.vex_results: list[str] = ["Type a query and press Enter (e.g. chmod, grep, SQLi, CIDR)."]

        # Browser state (interactive local lab URLs)
        self.browser_url = "http://web.lab.local/health"
        self.browser_body = list(LOCAL_PAGES[self.browser_url])

        # NetMap interactive + live Red vs Blue attack state
        self.firewall_blocking = False
        self.netmap_note = "Click FIREWALL node to toggle blocking BOT/SRC traffic."
        self.attack_active = False
        self.attacker_ip = ""
        self.attack_wave = 0
        self.attack_timer = 0.0
        self.uptime = 100.0
        self.pulses: list[float] = []

        # Achievement toast banner + Ctrl+K Command Palette state
        self.toast_text = ""
        self.toast_timer = 0.0
        self.palette_open = False
        self.palette_query = ""
        self.remote_host = None
        self.palette_actions = [
            ("Open Missions (283)", lambda: self._focus_win(self._get_win("missions"))),
            ("Open Terminal", lambda: self._focus_win(self._get_win("terminal"))),
            ("Open Code Editor", lambda: self._focus_win(self._get_win("editor"))),
            ("Open Files", lambda: self._focus_win(self._get_win("files"))),
            ("Open Browser (Lab)", lambda: self._focus_win(self._get_win("browser"))),
            ("Open NetMap", lambda: self._focus_win(self._get_win("netmap"))),
            ("Open VEX Notes (RAG)", lambda: self._focus_win(self._get_win("vex"))),
            ("Open ATX-Shop (GUI)", lambda: self._focus_win(self._get_win("shop"))),
            ("Open ATX-Mail (GUI Story)", lambda: self._focus_win(self._get_win("mail"))),
            ("Docker 3-Node Lab Status", lambda: self._run_terminal_cmd("dockerlab status")),
            ("Start Live Attack (Red vs Blue)", self._start_attack),
            ("Show Daily Quest", lambda: self._run_terminal_cmd("daily")),
            ("Show Operator Stats & Rank", lambda: self._run_terminal_cmd("stats")),
            ("Show Career Tracks", lambda: self._run_terminal_cmd("career")),
            ("Show Achievements", lambda: self._run_terminal_cmd("achievements")),
            ("Open ATX-Mail (Story Arc)", lambda: self._run_terminal_cmd("story")),
            ("Open ATX-Shop (CR Upgrades)", lambda: self._run_terminal_cmd("shop")),
            ("Scan Virtual Lab (netscan)", lambda: self._run_terminal_cmd("netscan")),
            ("Export GitHub Portfolio", lambda: self._run_terminal_cmd("export")),
            ("Export Bug Report (~/ZeroDay_BugReport.txt)", lambda: self._run_terminal_cmd("bugreport")),
            ("Toggle Rain Ambient", lambda: self._run_terminal_cmd("sound rain")),
            ("Next Music Track (ATX-Radio)", lambda: self._run_terminal_cmd("music next")),
            ("Play Old-School Rap Beat", lambda: self._run_terminal_cmd("music 3")),
            ("Return to Living Room", lambda: self.engine.switch_scene("room")),
        ]

        # Files state
        self._file_entries: list[Path] = []
        self.files_scroll = 0

    def on_enter(self) -> None:
        if self.engine.active_workspace:
            self.cwd = self.engine.active_workspace.resolve()
        self._refresh_files()
        if self.engine.db.get_setting("rival_revenge", "0") == "1":
            alert = "[STREET ALERT] KAI traced near 10.10.0.55 (rival.lab) -> run: netscan, then: ssh rival.lab"
            if alert not in self.term_lines:
                self.term_lines.append(alert)
                self.term_lines = self.term_lines[-24:]

    def _all_stages(self):
        return [s for t in self.engine.loader.tiers for s in t.stages]

    def _all_modules(self):
        out = []
        for s in self._all_stages():
            out.extend(s.modules)
        return out

    def _get_win(self, app_id: str) -> GameWindow | None:
        return next((w for w in self.windows if w.app_id == app_id), None)

    def _focus_win(self, w: GameWindow | None) -> None:
        if not w:
            return
        if w in self.windows:
            self.windows.remove(w)
            self.windows.append(w)
        w.visible = True
        w.minimized = False
        if w.app_id in ("terminal", "editor", "vex", "browser"):
            self.active_input = w.app_id
        if w.app_id == "files":
            self._refresh_files()

    def _get_clipboard_text(self) -> str:
        try:
            if not pygame.scrap.get_init():
                pygame.scrap.init()
            raw = pygame.scrap.get(pygame.SCRAP_TEXT)
            if raw:
                return raw.decode("utf-8", errors="ignore").replace("\x00", "")
        except Exception:
            pass
        return ""

    def _refresh_files(self) -> None:
        try:
            self._file_entries = sorted(self.cwd.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except Exception:
            self._file_entries = []
        self.files_scroll = min(self.files_scroll, max(0, len(self._file_entries) - 1))

    def _open_file_in_editor(self, path: Path) -> None:
        if not path.exists() or path.is_dir():
            return
        self.editor_file = path
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            text = ""
        self.editor_lines = text.splitlines() or [""]
        self.ed_row = 0
        self.ed_col = 0
        self.ed_scroll = 0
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

    def _start_mission_by_ref(self, ref: str) -> None:
        ref_clean = ref.strip().lower()
        all_mods = self._all_modules()
        card = None
        if ref_clean.isdigit():
            num = int(ref_clean)
            card = next((m for m in all_mods if m.number == num), None)
        else:
            card = next((m for m in all_mods if m.id.lower() == ref_clean), None)
        if not card:
            self.term_lines.append(f"start: mission '{ref}' not found (use 1..{len(all_mods)} or id)")
            return
        m = self.engine.loader.load_mission(card.id)
        if not m:
            self.term_lines.append(f"start: could not load {card.id}")
            return
        self.engine.active_mission = m
        self.engine.active_workspace = self.engine.loader.prepare_workspace(m)
        self.cwd = self.engine.active_workspace.resolve()
        self.step_idx = 0
        self.done_steps.clear()
        self.hint_open = False
        self.verify_msg = ""
        self.guide_tab = "step"
        self._refresh_files()
        self.term_lines.extend([
            f"=== Started M{m.number:03d}: {m.title[:48]} ===",
            f"cd ~/lab/{m.id}  (kind={m.kind}, diff={self.difficulty})",
        ])
        tw = self._get_win("terminal")
        gw = self._get_win("guide")
        if gw:
            gw.rect = pygame.Rect(838, 20, 424, 628)
        if m.kind == "code" and m.target_file:
            tf = self.cwd / m.target_file
            if not tf.exists() and m.starter_code:
                tf.write_text(m.starter_code, encoding="utf-8")
            ew = self._get_win("editor")
            if ew:
                ew.rect = pygame.Rect(126, 20, 696, 628)
            self._open_file_in_editor(tf)
            self._focus_win(gw)
        else:
            if tw:
                tw.rect = pygame.Rect(126, 20, 696, 628)
            self._focus_win(tw)
            self._focus_win(gw)
        self.engine.sfx.play("boot")

    def _current_steps(self) -> list[str]:
        m = self.engine.active_mission
        if not m:
            return ["Type 'start 01' (or open Missions) to begin!"]
        return list(m.checklist) or [m.goal_zero or m.summary]

    def _step_cmd(self, step_text: str) -> str:
        matches = [m.strip() for m in re.findall(r"`([^`]+)`", step_text) if m.strip()]
        if not matches:
            return ""
        for cand in reversed(matches):
            if " " in cand:
                return cand
        return matches[0]

    def _unlock(self, ach_id: str) -> None:
        got = unlock_achievement(self.engine.db, ach_id)
        if got:
            self.toast_text = f"★ ACHIEVEMENT: {got.title} — {got.desc}"
            self.toast_timer = 4.0
            self.engine.sfx.play("level_up")
            self.engine.spawn_sparks(VIRTUAL_W // 2, 60, PALETTE["amber"], 24)

    def _start_attack(self) -> None:
        self.attack_active = True
        self.firewall_blocking = False
        self.attacker_ip = f"198.51.100.{random.randint(15, 240)}"
        self.attack_wave = 0
        self.attack_timer = 0.5
        self.uptime = 100.0
        self.pulses = [0.0]
        self.netmap_note = f"ALERT! Active wave from {self.attacker_ip} — click FIREWALL or run: block {self.attacker_ip}"
        self.term_lines.extend([
            f"=== [ALERT] LIVE ATTACK FROM {self.attacker_ip} ===",
            "Stop it: click FIREWALL in NetMap or run 'block <ip>'!",
        ])
        self._focus_win(self._get_win("netmap"))
        self.engine.music.enter_alert()
        self.engine.sfx.play("alarm")

    def _stop_attack(self, by: str) -> None:
        if not self.attack_active:
            return
        self.attack_active = False
        self.firewall_blocking = True
        self.pulses.clear()
        dxp = self._award_xp(f"defense_{self.attacker_ip}", 250)
        self.netmap_note = f"BLOCKED {self.attacker_ip}! Attack stopped (+{dxp} XP)"
        self.term_lines.append(f"[PASS] Attack from {self.attacker_ip} stopped ({by})! +{dxp} XP")
        self._unlock("defender")
        self.engine.music.exit_alert()
        self._check_z2m()

    def _check_z2m(self) -> None:
        if int(self.engine.db.get_profile().get("xp", 0)) >= 1000:
            self._unlock("zero_to_master")

    def _award_xp(self, mission_id: str, base_xp: int) -> int:
        needs = self.engine.db.get_needs()
        mult = 1.15 if needs.get("focus", 0) >= 80 else 1.0
        if self.difficulty == "bachelor":
            mult *= 1.35
        elif self.difficulty == "master":
            mult *= 1.75
        dxp = self.engine.db.record_attempt(mission_id, self.difficulty, True, 1, 1, base_xp, mult, [])
        self._check_z2m()
        return dxp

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
        try:
            self._run_terminal_cmd_inner(cmd)
        except Exception as exc:
            from app.core.safety import log_crash
            lp = log_crash(f"terminal:{cmd[:80]}", exc)
            self.term_lines.append(f"[!] Ошибка команды ({type(exc).__name__}). Лог записан в {lp.name}")
            self.term_lines.append("    Введите 'bugreport', чтобы сохранить отчёт в ~/ZeroDay_BugReport.txt")
            self.term_lines = self.term_lines[-24:]
            self.engine.sfx.play("error")

    def _run_terminal_cmd_inner(self, cmd: str) -> None:
        cmd = cmd.strip()
        if not cmd:
            return
        self.term_history.append(cmd)
        self.hist_idx = len(self.term_history)
        self.term_lines.append(f"atx@lab:~$ {cmd}")
        low = cmd.lower()

        if self.blitz.active:
            ok, xp_b, cr_b, b_lines = self.blitz.check(cmd)
            if xp_b:
                self._award_xp("blitz", xp_b)
                self.engine.db.add_credits(cr_b)
                self.engine.sfx.play("level_up")
                self.engine.spawn_sparks(420, 320, PALETTE["green"], 18)
            elif "■ BLITZ" in (b_lines[0] if b_lines else ""):
                self.engine.music.exit_alert()
            else:
                self.engine.sfx.play("error")
            self.term_lines.extend(b_lines)
            self.term_lines = self.term_lines[-24:]
            return
        if low == "blitz":
            self.engine.music.enter_alert()
            self.term_lines.extend(self.blitz.start())
            self.term_lines = self.term_lines[-24:]
            return
        if low == "clear":
            self.term_lines = []
            return
        if low == "help":
            self.term_lines.extend([
                "С НУЛЯ:   basics | explain <слово>  (cat, grep, echo, >, \", -n, |...)",
                "Missions: missions | start <1..283|id> | hint | verify | notes",
                "Story/Net: story | story choose 1/2 | netscan | ssh <host> | exit",
                "Shop/Pro: shop | buy <id> | outfit <color> | exam [1-13] | career",
                "More:     blitz | attack | block <ip> | ask <q> | export | bugreport | music | Ctrl+K",
            ])
            self.term_lines = self.term_lines[-24:]
            return
        if low in ("bugreport", "report"):
            from app.core.safety import export_bug_report
            mid = self.engine.active_mission.id if self.engine.active_mission else ""
            out = export_bug_report(mid, self.engine.db.db_path)
            self.term_lines.extend([
                f"[OK] Баг-репорт сохранён: {out}",
                "Прикрепите этот файл, если нашли ошибку в миссии или UI.",
            ])
            self.term_lines = self.term_lines[-24:]
            self.engine.sfx.play("click")
            return
        if low in ("basics", "abc", "шпаргалка"):
            from app.core.basics_ru import format_basics
            self.term_lines.extend(format_basics())
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("nmap"):
            toks = cmd.split()[1:]
            target_ref = next((t for t in reversed(toks) if not t.startswith("-")), "")
            if not target_ref or "/24" in target_ref:
                self.term_lines.extend(format_netscan())
            else:
                h = find_host(target_ref)
                if h:
                    self.term_lines.extend([
                        f"Starting Nmap (ATX sandbox) against {h.hostname} ({h.ip})",
                        f"PORT/SERVICE : {h.ports}",
                        f"BANNER       : {h.banner}",
                        f"Connect: ssh {h.hostname}",
                    ])
                else:
                    self.term_lines.append(f"nmap: host '{target_ref}' not found in 10.10.0.0/24")
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith(("whois ", "dig ")):
            ref = cmd.split(None, 1)[1].strip()
            h = find_host(ref)
            if h:
                self.term_lines.append(f"[{cmd.split()[0]}] {h.hostname} -> {h.ip} | {h.banner}")
            else:
                self.term_lines.append(f"[{cmd.split()[0]}] local sandbox record for '{ref}' (use netscan)")
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("iptables"):
            self.firewall_blocking = True
            self.netmap_note = "FIREWALL: RULE ADDED — Blocking BOT/SRC!"
            self.term_lines.append("[iptables] DROP rule added for BOT/SRC -> FIREWALL ON!")
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("explain "):
            from app.core.basics_ru import explain_topic
            self.term_lines.extend(explain_topic(cmd[8:].strip()))
            self.term_lines = self.term_lines[-24:]
            return
        if low in ("story", "mail"):
            self._focus_win(self._get_win("mail"))
            self.term_lines.extend(format_story_mail(self.engine.db))
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("story choose "):
            arg = low.split()[-1]
            if arg in ("1", "2"):
                ok, msg, xpb, crb = make_story_choice(self.engine.db, int(arg))
                if ok:
                    dxp = self._award_xp("story_ch", xpb)
                    self.engine.db.add_credits(crb)
                    self.term_lines.extend([f"[STORY] {msg[:60]}", f"  +{dxp} XP  +{crb} CR"])
                    self.engine.sfx.play("level_up")
                else:
                    self.term_lines.append(msg)
            else:
                self.term_lines.append("Usage: story choose 1  or  story choose 2")
            self.term_lines = self.term_lines[-24:]
            return
        if low == "shop":
            self._focus_win(self._get_win("shop"))
            self.term_lines.extend(format_shop_report(self.engine.db))
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("dockerlab"):
            arg = low.split()[1] if len(low.split()) > 1 else "status"
            if arg == "up":
                self.term_lines.extend(docker_lab_up())
            elif arg == "down":
                self.term_lines.extend(docker_lab_down())
            else:
                self.term_lines.extend(docker_lab_status())
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("buy "):
            item_id = cmd.split(" ", 1)[1].strip()
            ok, msg = buy_item(self.engine.db, item_id)
            self.term_lines.append(f"[{'PASS' if ok else 'FAIL'}] {msg}")
            self.engine.sfx.play("level_up" if ok else "error")
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("outfit "):
            color = cmd.split(" ", 1)[1].strip().lower()
            if color == "green" or f"hoodie_{color}" in get_owned_items(self.engine.db):
                self.engine.db.set_setting("outfit", color)
                self.term_lines.append(f"[OK] Character hoodie outfit set to: {color}")
            else:
                self.term_lines.append(f"Buy 'hoodie_{color}' in shop first! (default: green)")
            self.term_lines = self.term_lines[-24:]
            return
        if low == "netscan":
            self.term_lines.extend(format_netscan())
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("ssh "):
            target = cmd.split(" ", 1)[1].strip()
            vh = find_host(target)
            if vh:
                self.remote_host = vh
                self.term_lines.extend([
                    f"Connected to {vh.hostname} ({vh.ip}) — {vh.banner}",
                    f"Files: {'  '.join(vh.files.keys())}  (use 'ls', 'cat <file>', 'exit')",
                ])
                self.engine.sfx.play("boot")
            else:
                self.term_lines.append(f"ssh: host '{target}' unreachable. Run 'netscan'.")
            self.term_lines = self.term_lines[-24:]
            return
        if self.remote_host:
            if low == "exit":
                self.term_lines.append(f"Connection to {self.remote_host.hostname} closed.")
                self.remote_host = None
            elif low == "ls":
                self.term_lines.append("  ".join(self.remote_host.files.keys()))
            elif low.startswith("cat "):
                fn = cmd.split(" ", 1)[1].strip()
                txt = self.remote_host.files.get(fn)
                if txt is not None:
                    self.term_lines.extend(txt.splitlines())
                else:
                    self.term_lines.append(f"cat: {fn}: No such file")
            else:
                self.term_lines.append(f"[{self.remote_host.hostname}] try: ls | cat <file> | exit")
            self.term_lines = self.term_lines[-24:]
            return
        if low in ("stats", "rank"):
            self.term_lines.extend(format_stats_report(self.engine.db, len(self._all_modules())))
            self.term_lines = self.term_lines[-24:]
            return
        if low == "daily" or low.startswith("daily "):
            dq = get_today_quest()
            claimed = self.engine.db.get_setting("daily_claimed", "") == dq.day_key
            if low == "daily claim":
                if claimed:
                    self.term_lines.append("[INFO] Today's daily quest reward already claimed!")
                else:
                    dxp = self._award_xp(f"daily_{dq.day_key}", dq.reward_xp)
                    self.engine.db.set_setting("daily_claimed", dq.day_key)
                    self.term_lines.append(f"[PASS] Daily Quest claimed! +{dxp} XP (+{dq.reward_cr} CR bonus)")
                    self.engine.sfx.play("level_up")
            else:
                st = "[CLAIMED]" if claimed else "[ACTIVE]"
                self.term_lines.extend([
                    f"=== DAILY QUEST {dq.day_key} {st} ===",
                    f"  {dq.title}  (+{dq.reward_xp} XP)",
                    f"  {dq.hint}  |  Claim: daily claim",
                ])
            self.term_lines = self.term_lines[-24:]
            return
        if low == "attack":
            self._start_attack()
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("block "):
            ip = cmd.split(" ", 1)[1].strip()
            if self.attack_active and ip == self.attacker_ip:
                self._stop_attack(f"block {ip}")
            elif self.attack_active:
                self.term_lines.append(f"[MISS] {ip} is not the attacking source. Check logs!")
                self.engine.sfx.play("error")
            else:
                self.term_lines.append(f"[OK] Rule added: DROP {ip} (no active wave).")
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("ask "):
            q = cmd.split(" ", 1)[1].strip()
            hits = self.rag.search(q, preferred_lang=self.engine.i18n.lang, limit=2)
            if not hits:
                self.term_lines.append(f"[VEX] No local RAG match for '{q}'.")
            else:
                for h in hits:
                    self.term_lines.append(f"[VEX · {h.source_type.upper()}] {h.title[:48]}")
                    snippet = h.content.replace("\n", " ").strip()
                    self.term_lines.append("  " + snippet[:62])
            self.term_lines = self.term_lines[-24:]
            return
        if low == "export":
            out_dir, count = export_github_portfolio(self.engine.db)
            self.term_lines.extend([
                f"[OK] Exported {count} Capstone/CR projects to:",
                f"  {out_dir}",
            ])
            self._unlock("portfolio")
            self.term_lines = self.term_lines[-24:]
            return
        if low == "achievements":
            self.term_lines.extend(format_achievements_report(self.engine.db))
            self.term_lines = self.term_lines[-24:]
            return
        if low == "music" or low.startswith("music "):
            args = low.split()[1:]
            if not args:
                self.term_lines.extend(self.engine.music.format_status())
            elif args[0] == "off":
                self.engine.music.stop()
                self.term_lines.append("[OK] ATX-Radio: OFF")
            elif args[0] == "next":
                title = self.engine.music.next_track()
                self.term_lines.append(f"[OK] Now playing: {title}")
            elif args[0] == "vol" and len(args) > 1 and args[1].isdigit():
                pct = self.engine.music.set_volume(int(args[1]))
                self.engine.db.set_setting("music_volume", str(pct))
                self.term_lines.append(f"[OK] Music volume: {pct}%")
            elif args[0].isdigit() and 1 <= int(args[0]) <= 5:
                title = self.engine.music.play_track(int(args[0]) - 1)
                self.term_lines.append(f"[OK] Now playing: {title}")
            else:
                self.term_lines.extend(self.engine.music.format_status())
            self.term_lines = self.term_lines[-24:]
            return
        if low == "sound" or low.startswith("sound "):
            arg = cmd.split()[1].lower() if len(cmd.split()) > 1 else "toggle"
            if arg == "off":
                self.engine.sfx.set_enabled(False)
                self.term_lines.append("[OK] Sound & rain ambient: OFF")
            elif arg == "on":
                self.engine.sfx.set_enabled(True)
                self.term_lines.append("[OK] Sound: ON (use 'sound rain' for ambient)")
            elif arg == "rain":
                on = self.engine.sfx.toggle_ambient()
                self.term_lines.append(f"[OK] Rain ambient: {'ON' if on else 'OFF'}")
            else:
                self.engine.sfx.set_enabled(not self.engine.sfx.enabled)
                self.term_lines.append(f"[OK] Sound: {'ON' if self.engine.sfx.enabled else 'OFF'}")
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("difficulty"):
            parts = low.split()
            if len(parts) > 1 and parts[1] in ("zero", "bachelor", "master"):
                self.difficulty = parts[1]
                self.engine.db.set_setting("difficulty", self.difficulty)
                self.term_lines.append(f"[OK] Difficulty set to: {self.difficulty}")
            else:
                self.term_lines.append(f"Current: {self.difficulty} (use: zero | bachelor | master)")
            return
        if low == "tools":
            self.term_lines.extend(format_tools_report())
            self.term_lines = self.term_lines[-24:]
            return
        if low == "career":
            self.term_lines.extend(format_career_report(self.engine.db.get_all_progress()))
            self.term_lines = self.term_lines[-24:]
            return
        if low == "missions":
            stages = self._all_stages()
            st = stages[self.stage_idx % len(stages)]
            prog = self.engine.db.get_all_progress()
            self.term_lines.append(f"=== Stage {st.id}/{len(stages)}: {st.title[:40]} ===")
            for m in st.modules[:10]:
                ok = "[OK]" if prog.get(m.id, {}).get("status") == "completed" else "[  ]"
                self.term_lines.append(f"{ok} {m.number:03d}  {m.title[:44]}")
            self.term_lines.append("Use: start <num>  or open Missions icon for all 15 stages")
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("start "):
            self._start_mission_by_ref(cmd.split(" ", 1)[1])
            self.term_lines = self.term_lines[-24:]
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
        if low == "exam" or low.startswith("exam "):
            parts = cmd.split()
            stage = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
            ch = self.exam_gen.generate(max(1, min(13, stage)))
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
                dxp = self._award_xp(f"exam_s{self.active_exam.stage}_{self.active_exam.seed}", 120)
                self.term_lines.extend([
                    f"[PASS] Correct! +{dxp} XP saved. Mini-interview:",
                    self.active_exam.interview_q[:66],
                    "Use: interview <your explanation>",
                ])
                self.engine.sfx.play("level_up")
                self.engine.spawn_sparks(480, 320, PALETTE["green"], 22)
            else:
                self.term_lines.append("[FAIL] Not quite. Try again or run: exam <stage>")
                self.engine.sfx.play("error")
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("interview "):
            if not self.active_exam:
                self.term_lines.append("No active exam. Run: exam 1")
                return
            ans = cmd.split(" ", 1)[1]
            ok, hits, total = self.active_exam.check_interview(ans)
            if ok:
                dxp = self._award_xp(f"iv_s{self.active_exam.stage}_{self.active_exam.seed}", 60)
                self.term_lines.append(f"[PASS] Interview ({hits}/{total}) +{dxp} XP saved!")
                self._unlock("exam_ace")
                self._unlock("first_blood")
                self.engine.sfx.play("level_up")
            else:
                self.term_lines.append(f"[INFO] Keywords matched: {hits}/{total}")
            self.term_lines.append(self.active_exam.interview_explanation[:66])
            self.term_lines = self.term_lines[-24:]
            return
        if low.startswith("dirty check "):
            if not self.active_dirty:
                self.term_lines.append("No dirty dataset active. Run: dirty auth|jsonl|csv")
                return
            val = cmd.split(" ", 2)[2].strip().lower()
            gt = self.active_dirty.ground_truth
            ok = False
            if "attacker_ip" in gt:
                ok = val == gt["attacker_ip"].lower()
            elif "high_or_critical" in gt:
                ok = val == str(gt["high_or_critical"])
            elif "inactive_admins" in gt:
                got_set = {x.strip().lower() for x in val.replace(" ", ",").split(",") if x.strip()}
                ok = got_set == {x.lower() for x in gt["inactive_admins"]}
            if ok:
                dxp = self._award_xp(f"dirty_{self.active_dirty.name}", 150)
                self.term_lines.append(f"[PASS] Exact match! +{dxp} XP saved.")
                self._unlock("dirty_survivor")
                self.engine.sfx.play("level_up")
            else:
                self.term_lines.append("[FAIL] Incorrect. Re-check the messy dataset in ~/lab/.")
                self.engine.sfx.play("error")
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
            self.active_dirty = ds
            self.term_lines.extend([
                f"[OK] Generated {ds.name} ({ds.line_count} lines) in ~/lab/",
                ds.summary[:66],
                "Submit with: dirty check <answer>",
            ])
            self._refresh_files()
            self.term_lines = self.term_lines[-24:]
            return

        head_tok = low.split()[0] if low.split() else ""
        if head_tok in (
            "sqlmap", "ffuf", "gobuster", "nikto", "subfinder", "curl",
            "tcpdump", "tshark", "nc", "netcat", "openssl", "john", "hashcat",
            "hydra", "file", "strings", "objdump", "gdb", "strace", "r2", "radare2",
        ):
            from app.core.tool_runner import ToolRunner
            res = ToolRunner().execute(cmd)
            for ln in res.output.splitlines()[:18]:
                self.term_lines.append(ln[:70])
            if res.hint:
                self.term_lines.append("HINT: " + res.hint[:64])
            self.term_lines = self.term_lines[-24:]
            return

        sandbox_root = (self.engine.active_workspace or self.cwd).resolve()
        new_cwd, lines = run_emu_command(cmd, self.cwd, sandbox_root)
        self.cwd = new_cwd
        for ln in lines[:18]:
            self.term_lines.append(ln[:66])
        self._refresh_files()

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
            self.verify_msg = "No active mission"
            self.verify_ok = False
            return
        if self.editor_dirty and self.editor_file:
            self._save_editor_file()
        code = ""
        if m.target_file and (ws / m.target_file).exists():
            code = (ws / m.target_file).read_text(encoding="utf-8")
        try:
            res = self.engine.runner.verify(m, ws, code or m.starter_code, self.difficulty)
        except Exception as exc:
            from app.core.safety import log_crash
            lp = log_crash(f"verify:{m.id}", exc)
            self.verify_ok = False
            self.verify_msg = f"Verify error -> {lp.name} (run: bugreport)"
            self.term_lines.append(f"[!] Ошибка проверки {m.id} ({type(exc).__name__}). Лог: {lp.name}")
            self.term_lines = self.term_lines[-24:]
            self.engine.sfx.play("error")
            return
        self.verify_ok = res.passed
        if res.passed:
            needs = self.engine.db.get_needs()
            mult = 1.15 if needs.get("focus", 0) >= 80 else 1.0
            if self.difficulty == "bachelor":
                mult *= 1.35
            elif self.difficulty == "master":
                mult *= 1.75
            dxp = self.engine.db.record_attempt(
                m.id, self.difficulty, True, res.score, res.max_score, m.xp, mult,
                [{"name": c.name, "passed": c.passed, "message": c.message} for c in res.checks],
            )
            bonus_tag = " (Focus×1.15)" if needs.get("focus", 0) >= 80 else ""
            self.verify_msg = f"PASS ({res.score}/{res.max_score}) +{dxp} XP{bonus_tag}"
            self._unlock("first_blood")
            if m.id.startswith("cr"):
                self._unlock("bug_hunter")
            self._check_z2m()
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

    def _tx(self, ru: str, en: str) -> str:
        return ru if self.engine.i18n.lang == "ru" else en

    def _push_undo(self) -> None:
        self.ed_undo.append((list(self.editor_lines), self.ed_row, self.ed_col))
        if len(self.ed_undo) > 60:
            self.ed_undo.pop(0)

    def _pop_undo(self) -> None:
        if not self.ed_undo:
            return
        lines, r, c = self.ed_undo.pop()
        self.editor_lines = lines
        self.ed_row = r
        self.ed_col = c
        self.editor_dirty = True
        self._ensure_ed_visible()

    def _run_editor_file(self) -> None:
        if not self.editor_file:
            return
        if self.editor_dirty:
            self._save_editor_file()
        import subprocess, sys
        tw = self._get_win("terminal")
        if self.editor_file.suffix == ".c":
            res = compile_and_run_c(self.editor_file)
            out = (res.stdout + ("\n" + res.stderr if res.stderr else "")).strip()
            self.term_lines.append(f"=== gcc [{res.mode}] {self.editor_file.name} ===")
        elif self.editor_file.suffix == ".py":
            try:
                r = subprocess.run([sys.executable, "-B", str(self.editor_file)], capture_output=True, text=True, timeout=5, cwd=str(self.editor_file.parent))
                out = (r.stdout + ("\n" + r.stderr if r.stderr else "")).strip()
            except subprocess.TimeoutExpired:
                out = "[TIMEOUT] Execution exceeded 5s."
            self.term_lines.append(f"=== python3 {self.editor_file.name} ===")
        else:
            self.term_lines.append(f"[INFO] Saved {self.editor_file.name} (click Verify to check).")
            self._focus_win(tw)
            return
        for ln in (out.splitlines()[:10] or ["(no output)"]):
            self.term_lines.append(ln[:66])
        self.term_lines = self.term_lines[-24:]
        self._focus_win(tw)
        self.engine.sfx.play("click")

    def _ensure_ed_visible(self) -> None:
        if self.ed_row < self.ed_scroll:
            self.ed_scroll = self.ed_row
        elif self.ed_row >= self.ed_scroll + 22:
            self.ed_scroll = self.ed_row - 21
        if self.ed_col < self.ed_hscroll:
            self.ed_hscroll = self.ed_col
        elif self.ed_col >= self.ed_hscroll + 66:
            self.ed_hscroll = self.ed_col - 65

    def handle_event(self, event: pygame.event.Event, mpos: tuple[int, int]) -> None:
        mx, my = mpos
        if event.type == pygame.MOUSEWHEEL:
            top = self.windows[-1] if self.windows else None
            if top and top.visible and not top.minimized:
                if top.app_id == "missions":
                    max_s = max(0, len(self._all_stages()[self.stage_idx % len(self._all_stages())].modules) - 12)
                    self.missions_scroll = max(0, min(max_s, self.missions_scroll - event.y * 2))
                elif top.app_id == "arsenal":
                    from app.core.arsenal_catalog import TOOLS
                    self.arsenal_scroll = max(0, min(max(0, len(TOOLS) - 12), self.arsenal_scroll - event.y * 2))
                elif top.app_id == "files":
                    self.files_scroll = max(0, min(max(0, len(self._file_entries) - 8), self.files_scroll - event.y * 2))
                elif top.app_id == "editor":
                    self.ed_scroll = max(0, min(max(0, len(self.editor_lines) - 10), self.ed_scroll - event.y * 2))
            return

        if event.type == pygame.KEYDOWN:
            mods = getattr(event, "mod", 0) | pygame.key.get_mods()
            # Global Ctrl+K / F1 Command Palette!
            if ((mods & pygame.KMOD_CTRL) and event.key == pygame.K_k) or event.key == pygame.K_F1:
                self.palette_open = not self.palette_open
                self.palette_query = ""
                self.engine.sfx.play("click")
                return
            if self.palette_open:
                if event.key == pygame.K_ESCAPE:
                    self.palette_open = False
                elif event.key == pygame.K_RETURN:
                    q = self.palette_query.strip().lower()
                    hits = [(lbl, fn) for lbl, fn in self.palette_actions if q in lbl.lower()]
                    self.palette_open = False
                    if hits:
                        hits[0][1]()
                        self.engine.sfx.play("click")
                elif event.key == pygame.K_BACKSPACE:
                    self.palette_query = self.palette_query[:-1]
                elif event.unicode and ord(event.unicode) >= 32:
                    self.palette_query += event.unicode
                return
            if event.key == pygame.K_ESCAPE:
                self.engine.switch_scene("room")
                return
            if self.active_input == "terminal":
                if (mods & pygame.KMOD_CTRL) and event.key == pygame.K_l:
                    self.term_lines = []
                elif (mods & pygame.KMOD_CTRL) and event.key == pygame.K_c:
                    self.term_lines.append(f"atx@lab:~$ {self.term_input}^C")
                    self.term_input = ""
                    self.term_lines = self.term_lines[-24:]
                elif (mods & pygame.KMOD_CTRL) and event.key == pygame.K_v:
                    clip = self._get_clipboard_text()
                    if clip:
                        self.term_input += clip.splitlines()[0][:120]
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
                if not self.editor_lines:
                    self.editor_lines = [""]
                if (mods & pygame.KMOD_CTRL) and event.key == pygame.K_s:
                    self._save_editor_file()
                elif (mods & pygame.KMOD_CTRL) and event.key == pygame.K_z:
                    self._pop_undo()
                elif (mods & pygame.KMOD_CTRL) and event.key == pygame.K_r:
                    self._run_editor_file()
                elif (mods & pygame.KMOD_CTRL) and event.key == pygame.K_v:
                    clip = self._get_clipboard_text()
                    if clip:
                        self._push_undo()
                        ln = self.editor_lines[self.ed_row]
                        ins = clip.splitlines()[0][:140]
                        self.editor_lines[self.ed_row] = ln[:self.ed_col] + ins + ln[self.ed_col:]
                        self.ed_col += len(ins)
                        self.editor_dirty = True
                elif event.key == pygame.K_DELETE:
                    ln = self.editor_lines[self.ed_row]
                    if self.ed_col < len(ln):
                        self._push_undo()
                        self.editor_lines[self.ed_row] = ln[:self.ed_col] + ln[self.ed_col + 1:]
                        self.editor_dirty = True
                    elif self.ed_row + 1 < len(self.editor_lines):
                        self._push_undo()
                        self.editor_lines[self.ed_row] = ln + self.editor_lines.pop(self.ed_row + 1)
                        self.editor_dirty = True
                elif event.key == pygame.K_LEFT:
                    if self.ed_col > 0:
                        self.ed_col -= 1
                    elif self.ed_row > 0:
                        self.ed_row -= 1
                        self.ed_col = len(self.editor_lines[self.ed_row])
                elif event.key == pygame.K_RIGHT:
                    if self.ed_col < len(self.editor_lines[self.ed_row]):
                        self.ed_col += 1
                    elif self.ed_row + 1 < len(self.editor_lines):
                        self.ed_row += 1
                        self.ed_col = 0
                elif event.key == pygame.K_UP and self.ed_row > 0:
                    self.ed_row -= 1
                    self.ed_col = min(self.ed_col, len(self.editor_lines[self.ed_row]))
                elif event.key == pygame.K_DOWN and self.ed_row + 1 < len(self.editor_lines):
                    self.ed_row += 1
                    self.ed_col = min(self.ed_col, len(self.editor_lines[self.ed_row]))
                elif event.key == pygame.K_HOME:
                    self.ed_col = 0
                elif event.key == pygame.K_END:
                    self.ed_col = len(self.editor_lines[self.ed_row])
                elif event.key == pygame.K_TAB:
                    self._push_undo()
                    ln = self.editor_lines[self.ed_row]
                    self.editor_lines[self.ed_row] = ln[:self.ed_col] + "    " + ln[self.ed_col:]
                    self.ed_col += 4
                    self.editor_dirty = True
                elif event.key == pygame.K_RETURN:
                    self._push_undo()
                    ln = self.editor_lines[self.ed_row]
                    self.editor_lines[self.ed_row] = ln[:self.ed_col]
                    self.editor_lines.insert(self.ed_row + 1, ln[self.ed_col:])
                    self.ed_row += 1
                    self.ed_col = 0
                    self.editor_dirty = True
                elif event.key == pygame.K_BACKSPACE:
                    self._push_undo()
                    if self.ed_col > 0:
                        ln = self.editor_lines[self.ed_row]
                        self.editor_lines[self.ed_row] = ln[:self.ed_col - 1] + ln[self.ed_col:]
                        self.ed_col -= 1
                        self.editor_dirty = True
                    elif self.ed_row > 0:
                        prev = self.editor_lines[self.ed_row - 1]
                        self.ed_col = len(prev)
                        self.editor_lines[self.ed_row - 1] = prev + self.editor_lines.pop(self.ed_row)
                        self.ed_row -= 1
                        self.editor_dirty = True
                elif event.unicode and ord(event.unicode) >= 32:
                    self._push_undo()
                    ln = self.editor_lines[self.ed_row]
                    self.editor_lines[self.ed_row] = ln[:self.ed_col] + event.unicode + ln[self.ed_col:]
                    self.ed_col += 1
                    self.editor_dirty = True
                    self.engine.sfx.play("key")
                self._ensure_ed_visible()
                return
            if self.active_input == "browser":
                if event.key == pygame.K_RETURN:
                    url = self.browser_url.strip()
                    self.browser_body = list(LOCAL_PAGES.get(url, [
                        "HTTP/1.1 404 Not Found", "", f"Unknown lab URL: {url}", "Try: http://web.lab.local/health",
                    ]))
                elif event.key == pygame.K_BACKSPACE:
                    self.browser_url = self.browser_url[:-1]
                elif event.unicode and ord(event.unicode) >= 32:
                    self.browser_url += event.unicode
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
            if self.start_open:
                menu_ids = ["terminal", "missions", "files", "editor", "browser", "netmap", "vex", "shop", "mail", "room"]
                mr = pygame.Rect(10, ty - (len(menu_ids) * 38 + 18), 232, len(menu_ids) * 38 + 18)
                if mr.collidepoint(mpos):
                    idx = (my - mr.y - 9) // 38
                    self.start_open = False
                    if 0 <= idx < len(menu_ids):
                        aid = menu_ids[idx]
                        if aid == "room":
                            self.engine.switch_scene("room")
                        else:
                            self._focus_win(self._get_win(aid))
                        self.engine.sfx.play("click")
                    return
                self.start_open = False

            if pygame.Rect(10, ty + 6, 90, 32).collidepoint(mpos):
                self.start_open = not self.start_open
                self.engine.sfx.play("click")
                return

            if pygame.Rect(VIRTUAL_W - 150, ty + 8, 64, 28).collidepoint(mpos):
                self.engine.i18n.toggle()
                self.engine.db.set_setting("language", self.engine.i18n.lang)
                self.engine.sfx.play("click")
                return

            bx = 110
            for w in self.windows:
                if not w.visible:
                    continue
                if pygame.Rect(bx, ty + 6, 110, 32).collidepoint(mpos):
                    self._focus_win(w)
                    self.engine.sfx.play("click")
                    return
                bx += 116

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

            now_ms = pygame.time.get_ticks()
            for app_id, _, _, r in self.icons:
                if r.collidepoint(mpos):
                    if self._last_click_id == app_id and now_ms - self._last_click_ts < 450:
                        if app_id == "blitz":
                            self._focus_win(self._get_win("terminal"))
                            self._run_terminal_cmd("blitz")
                        elif app_id == "attack":
                            self._focus_win(self._get_win("netmap"))
                            self._run_terminal_cmd("attack")
                        elif app_id == "radio":
                            tr = self.engine.music.next_track()
                            self.toast_text = f"♫ {tr}"
                            self.toast_timer = 2.6
                        elif app_id == "city":
                            self.engine.switch_scene("city")
                        else:
                            self._focus_win(self._get_win(app_id))
                        self.engine.sfx.play("click")
                    self._last_click_id = app_id
                    self._last_click_ts = now_ms
                    return

    def _handle_window_click(self, w: GameWindow, mpos: tuple[int, int]) -> None:
        b = w.body_rect()
        if w.app_id == "guide":
            # 4 tab buttons across top of guide
            tabs = ("step", "theory", "example", "life")
            tw = (b.w - 36) // 4
            for i, tid in enumerate(tabs):
                tr = pygame.Rect(b.x + 18 + i * tw, b.y + 12, tw - 4, 28)
                if tr.collidepoint(mpos):
                    self.guide_tab = tid
                    self.engine.sfx.play("click")
                    return
            if self.guide_tab == "step":
                steps = self._current_steps()
                cmd = self._step_cmd(steps[self.step_idx]) if steps else ""
                if cmd and pygame.Rect(b.x + 18, b.y + 322, b.w - 36, 38).collidepoint(mpos):
                    self.term_input = cmd
                    self.active_input = "terminal"
                    self._focus_win(self._get_win("terminal"))
                    self.engine.sfx.play("click")
                elif pygame.Rect(b.x + 18, b.y + 372, b.w - 36, 34).collidepoint(mpos):
                    self.hint_open = not self.hint_open
                    self.engine.sfx.play("click")
                elif pygame.Rect(b.x + 18, b.bottom - 52, 74, 36).collidepoint(mpos) and self.step_idx > 0:
                    self.step_idx -= 1
                elif pygame.Rect(b.x + 102, b.bottom - 52, 74, 36).collidepoint(mpos) and self.step_idx < len(steps) - 1:
                    self.step_idx += 1
            if pygame.Rect(b.right - 160, b.bottom - 52, 142, 36).collidepoint(mpos):
                self._run_verify()
        elif w.app_id == "missions":
            stages = self._all_stages()
            if pygame.Rect(b.x + 16, b.y + 12, 42, 30).collidepoint(mpos):
                self.stage_idx = (self.stage_idx - 1) % len(stages)
                self.missions_scroll = 0
                return
            if pygame.Rect(b.right - 58, b.y + 12, 42, 30).collidepoint(mpos):
                self.stage_idx = (self.stage_idx + 1) % len(stages)
                self.missions_scroll = 0
                return
            idx = (mpos[1] - (b.y + 58)) // 32 + self.missions_scroll
            st = stages[self.stage_idx]
            if 0 <= idx < len(st.modules):
                w.visible = False
                self._start_mission_by_ref(st.modules[idx].id)
        elif w.app_id == "files":
            if pygame.Rect(b.x + 14, b.y + 46, 120, 24).collidepoint(mpos):
                root = (self.engine.active_workspace or self.cwd).resolve()
                if self.cwd != root and self.cwd.parent != self.cwd:
                    self.cwd = self.cwd.parent
                    self.files_scroll = 0
                    self._refresh_files()
                return
            idx = (mpos[1] - (b.y + 76)) // 26 + self.files_scroll
            if 0 <= idx < len(self._file_entries):
                entry = self._file_entries[idx]
                if entry.is_dir():
                    self.cwd = entry
                    self.files_scroll = 0
                    self._refresh_files()
                else:
                    self._open_file_in_editor(entry)
        elif w.app_id == "netmap":
            fw_rect = pygame.Rect(b.x + 214, b.y + 156, 132, 48)
            if fw_rect.collidepoint(mpos):
                if self.attack_active:
                    self._stop_attack("FIREWALL click")
                else:
                    self.firewall_blocking = not self.firewall_blocking
                    self.netmap_note = "FIREWALL: BLOCKING BOT/SRC traffic!" if self.firewall_blocking else "FIREWALL: OPEN (click to block BOT/SRC)."
                self.engine.sfx.play("click")
        elif w.app_id == "shop":
            owned = get_owned_items(self.engine.db)
            for i, it in enumerate(SHOP_ITEMS):
                btn_r = pygame.Rect(b.right - 134, b.y + 52 + i * 56 + 6, 114, 34)
                if btn_r.collidepoint(mpos):
                    if it.id in owned:
                        if it.id.startswith("hoodie_"):
                            col = it.id.split("_", 1)[1]
                            self.engine.db.set_setting("outfit", col)
                            self.toast_text = f"Outfit changed to {col}!"
                            self.toast_timer = 2.5
                    else:
                        ok, msg = buy_item(self.engine.db, it.id)
                        self.toast_text = msg
                        self.toast_timer = 3.0
                        self.engine.sfx.play("level_up" if ok else "error")
                    return
        elif w.app_id == "netmap":
            if pygame.Rect(b.x + 177, b.y + 173, 116, 44).collidepoint(mpos):
                self.firewall_blocking = not self.firewall_blocking
                self.netmap_note = "FIREWALL: BLOCKING BOT/SRC traffic!" if self.firewall_blocking else "FIREWALL: ALLOWING all traffic (vulnerable!)"
                self.engine.sfx.play("click")
                return
            for hx, hy, ip, hn in (
                (b.x + 410, b.y + 82, "10.10.0.1", "gateway.lab"),
                (b.x + 560, b.y + 82, "10.10.0.10", "web.lab"),
                (b.x + 410, b.y + 165, "10.10.0.20", "api.lab"),
                (b.x + 560, b.y + 165, "10.10.0.30", "db.lab"),
                (b.x + 410, b.y + 248, "10.10.0.55", "rival.lab"),
                (b.x + 560, b.y + 248, "10.10.0.99", "vault.lab"),
            ):
                if pygame.Rect(hx - 62, hy - 22, 124, 44).collidepoint(mpos):
                    self._focus_win(self._get_win("terminal"))
                    self._run_terminal_cmd(f"nmap {ip}")
                    self.engine.sfx.play("click")
                    return
            return
        elif w.app_id == "arsenal":
            from app.core.arsenal_catalog import TOOLS
            idx = (mpos[1] - (b.y + 44)) // 26 + self.arsenal_scroll
            if b.x + 12 <= mpos[0] <= b.x + 228 and 0 <= idx < len(TOOLS):
                self.arsenal_idx = idx
                self.engine.sfx.play("click")
                return
            run_r = pygame.Rect(b.x + 250, b.bottom - 54, b.w - 270, 38)
            if run_r.collidepoint(mpos):
                t = TOOLS[self.arsenal_idx % len(TOOLS)]
                self._focus_win(self._get_win("terminal"))
                self.term_input = t.sample_cmd
                self.active_input = "terminal"
                self.engine.sfx.play("click")
                return
        elif w.app_id == "mail":
            ch_idx, choices = get_story_state(self.engine.db)
            if len(choices) < len(STORY_CHAPTERS):
                for num, y_off in ((1, 210), (2, 260)):
                    cr = pygame.Rect(b.x + 20, b.y + y_off, b.w - 40, 38)
                    if cr.collidepoint(mpos):
                        ok, msg, xpb, crb = make_story_choice(self.engine.db, num)
                        if ok:
                            dxp = self._award_xp("story_ch", xpb)
                            self.engine.db.add_credits(crb)
                            self.toast_text = f"{msg} (+{dxp} XP, +{crb} CR)"
                            self.toast_timer = 3.5
                            self.engine.sfx.play("level_up")
                        else:
                            self.toast_text = msg
                            self.toast_timer = 3.5
                            self.engine.sfx.play("error")
                        return
        elif w.app_id == "editor":
            if pygame.Rect(b.right - 92, b.y + 6, 80, 24).collidepoint(mpos):
                self._save_editor_file()
                return
            if pygame.Rect(b.right - 180, b.y + 6, 80, 24).collidepoint(mpos):
                self._run_editor_file()
                return
            # Click anywhere inside code area to place cursor!
            if mpos[1] >= b.y + 44 and self.editor_lines:
                row = self.ed_scroll + (mpos[1] - (b.y + 44)) // 22
                row = max(0, min(len(self.editor_lines) - 1, row))
                ft = get_font(14)
                ln = self.editor_lines[row]
                rel_x = max(0, mpos[0] - (b.x + 42))
                best_col = self.ed_hscroll
                for c in range(self.ed_hscroll, len(ln) + 1):
                    if ft.size(ln[self.ed_hscroll:c])[0] <= rel_x + 4:
                        best_col = c
                    else:
                        break
                self.ed_row = row
                self.ed_col = best_col
                self._ensure_ed_visible()

    def update(self, dt: float) -> None:
        self._t += dt
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)
        if self.attack_active:
            self.uptime = max(0.0, self.uptime - dt * 2.2)
            self.attack_timer -= dt
            # Move red pulses across NetMap
            self.pulses = [p + dt * 0.9 for p in self.pulses if p + dt * 0.9 < 1.0]
            if self.attack_timer <= 0:
                waves = [
                    f"[WAVE 1] Port Scan from {self.attacker_ip} -> ports 22,80,443",
                    f"[WAVE 2] SSH Brute Force from {self.attacker_ip} (14 fails)",
                    f"[WAVE 3] SQLi Probe from {self.attacker_ip} on /user?name=...",
                    f"[WAVE 4] Data Exfiltration attempt from {self.attacker_ip}!",
                ]
                msg = waves[min(self.attack_wave, len(waves) - 1)]
                self.attack_wave += 1
                self.attack_timer = 2.4
                self.pulses.append(0.0)
                self.term_lines.append(msg[:66])
                self.term_lines = self.term_lines[-24:]
                self.engine.sfx.play("alarm")
            if self.uptime <= 0:
                self.attack_active = False
                self.pulses.clear()
                self.netmap_note = "SERVICE DOWN (0% Uptime). Run 'attack' to retry!"
                self.term_lines.append("[FAIL] Uptime hit 0%! Service compromised. Run 'attack' to retry.")

    def draw(self, surf: pygame.Surface) -> None:
        mpos = pygame.mouse.get_pos()
        ds = pygame.display.get_surface()
        if ds:
            ww, wh = ds.get_size()
            if ww > 0 and wh > 0:
                mpos = (int(mpos[0] * VIRTUAL_W / ww), int(mpos[1] * VIRTUAL_H / wh))

        surf.blit(self._wallpaper, (0, 0))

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

        for i, w in enumerate(self.windows):
            if not w.visible or w.minimized:
                continue
            self._draw_window(surf, w, i == len(self.windows) - 1, mpos)

        ty = VIRTUAL_H - self.TASKBAR_H
        tb_s = pygame.Surface((VIRTUAL_W, self.TASKBAR_H), pygame.SRCALPHA)
        pygame.draw.rect(tb_s, (8, 12, 20, 240), (0, 0, VIRTUAL_W, self.TASKBAR_H))
        pygame.draw.rect(tb_s, (18, 28, 42, 160), (0, 0, VIRTUAL_W, 14))
        surf.blit(tb_s, (0, ty))
        pygame.draw.line(surf, PALETTE["border_hi"], (0, ty), (VIRTUAL_W, ty), 1)
        pygame.draw.line(surf, PALETTE["cyan"], (0, ty), (180, ty), 1)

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
            pygame.draw.circle(surf, PALETTE["green"] if active else PALETTE["dim"], (wr.x + 13, wr.centery), 2)
            tl = get_font(12, bold=True).render(w.tab_label, True, PALETTE["text"] if active else PALETTE["muted"])
            surf.blit(tl, (wr.x + 22, wr.centery - tl.get_height() // 2))
            bx += 116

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

        # Subtle Focus break reminder pill if Focus drops below 45%
        needs = self.engine.db.get_needs()
        if needs.get("focus", 100) < 45:
            fp_r = pygame.Rect(VIRTUAL_W - 560, ty + 8, 220, 28)
            pygame.draw.rect(surf, (44, 30, 12), fp_r, border_radius=6)
            pygame.draw.rect(surf, PALETTE["amber"], fp_r, 1, border_radius=6)
            surf.blit(get_font(11, bold=True).render(self._tx("☕ Выпей кофе (+15% XP)", "☕ Drink coffee (+15% XP)"), True, PALETTE["amber"]), (fp_r.x + 12, fp_r.y + 7))

        if self.start_open:
            items = [
                ("terminal", "Terminal"), ("missions", "Missions"), ("files", "Files"),
                ("editor", "Editor"), ("browser", "Browser"), ("netmap", "NetMap"),
                ("vex", "VEX Notes"), ("shop", "ATX-Shop"), ("mail", "ATX-Mail"), ("room", "Back to Room"),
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

        if self.palette_open:
            dim = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
            dim.fill((0, 0, 0, 120))
            surf.blit(dim, (0, 0))
            pr = pygame.Rect(VIRTUAL_W // 2 - 270, 96, 540, 404)
            draw_glow_rect(surf, pr, PALETTE["cyan"], radius=12, layers=3, spread=4, max_alpha=36)
            pygame.draw.rect(surf, (10, 16, 25), pr, border_radius=10)
            pygame.draw.rect(surf, PALETTE["cyan"], pr, 1, border_radius=10)
            draw_corner_ticks(surf, pr, PALETTE["green"], length=12, thickness=2, pad=4)
            ib = pygame.Rect(pr.x + 14, pr.y + 14, pr.w - 28, 36)
            pygame.draw.rect(surf, PALETTE["term_bg"], ib, border_radius=6)
            pygame.draw.rect(surf, PALETTE["border_hi"], ib, 1, border_radius=6)
            surf.blit(get_font(14).render(f"> {self.palette_query}_", True, PALETTE["cyan"]), (ib.x + 12, ib.y + 9))
            q = self.palette_query.strip().lower()
            hits = [(lbl, fn) for lbl, fn in self.palette_actions if q in lbl.lower()][:9]
            for i, (lbl, _fn) in enumerate(hits):
                rr = pygame.Rect(pr.x + 14, pr.y + 62 + i * 36, pr.w - 28, 32)
                if i == 0:
                    pygame.draw.rect(surf, (20, 38, 56), rr, border_radius=6)
                    pygame.draw.rect(surf, PALETTE["green"], rr, 1, border_radius=6)
                surf.blit(get_font(13, bold=(i == 0)).render(lbl, True, PALETTE["text"] if i == 0 else PALETTE["muted"]), (rr.x + 12, rr.y + 7))

        if self.toast_timer > 0 and self.toast_text:
            tr = pygame.Rect(VIRTUAL_W // 2 - 250, 14, 500, 40)
            draw_glow_rect(surf, tr, PALETTE["amber"], radius=8, layers=3, spread=3, max_alpha=44)
            pygame.draw.rect(surf, (24, 20, 10), tr, border_radius=8)
            pygame.draw.rect(surf, PALETTE["amber"], tr, 1, border_radius=8)
            tt = get_font(12, bold=True).render(self.toast_text[:66], True, PALETTE["amber"])
            surf.blit(tt, tt.get_rect(center=tr.center))

    def _draw_window(self, surf: pygame.Surface, w: GameWindow, focused: bool, mpos: tuple[int, int] = (0, 0)) -> None:
        draw_glass_window_chrome(surf, w.rect, w.title, focused, w.min_rect(), w.max_rect(), w.close_rect(), mpos)
        b = w.body_rect()
        prev = surf.get_clip()
        surf.set_clip(b)
        if w.app_id == "terminal":
            pygame.draw.rect(surf, PALETTE["term_bg"], b)
            ft = get_font(14)
            for i, ln in enumerate(self.term_lines):
                col = PALETTE["text"]
                if ln.startswith("===") or ln.startswith("Вопрос"):
                    col = PALETTE["amber"]
                elif ln.startswith("[FAIL]") or ln.startswith("✗") or "not found" in ln.lower() or ln.startswith("Traceback"):
                    col = PALETTE["red"]
                elif ln.startswith("✓") or ln.startswith("[PASS]"):
                    col = PALETTE["green"]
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
            self._draw_missions(surf, b, mpos)
        elif w.app_id == "files":
            self._draw_files(surf, b)
        elif w.app_id == "editor":
            self._draw_editor(surf, b, mpos)
        elif w.app_id == "browser":
            self._draw_browser(surf, b)
        elif w.app_id == "netmap":
            self._draw_netmap(surf, b)
        elif w.app_id == "vex":
            self._draw_vex(surf, b)
        elif w.app_id == "arsenal":
            self._draw_arsenal(surf, b, mpos)
        elif w.app_id == "shop":
            self._draw_shop(surf, b, mpos)
        elif w.app_id == "mail":
            self._draw_mail(surf, b, mpos)
        surf.set_clip(prev)
        draw_resize_grip(surf, w.rect, focused)

    def _draw_files(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        p_str = str(self.cwd)
        if len(p_str) > 52:
            p_str = "…" + p_str[-51:]
        surf.blit(get_font(12, bold=True).render(f"Path: {p_str}", True, PALETTE["cyan"]), (b.x + 14, b.y + 12))
        pygame.draw.line(surf, PALETTE["border"], (b.x, b.y + 38), (b.right, b.y + 38))
        f13 = get_font(13)
        surf.blit(f13.render("[UP]   ..", True, PALETTE["cyan"]), (b.x + 14, b.y + 46))
        visible = self._file_entries[self.files_scroll:self.files_scroll + 14]
        for i, entry in enumerate(visible):
            icon = "[DIR] " if entry.is_dir() else "[FILE]"
            col = PALETTE["amber"] if entry.is_dir() else PALETTE["text"]
            surf.blit(f13.render(f"{icon}  {entry.name}", True, col), (b.x + 14, b.y + 76 + i * 26))

    def _draw_editor(self, surf: pygame.Surface, b: pygame.Rect, mpos: tuple[int, int] = (0, 0)) -> None:
        tag = f"{self.editor_file.name if self.editor_file else 'untitled'}{' *' if self.editor_dirty else ''}  Ln {self.ed_row + 1}, Col {self.ed_col + 1}  (Ctrl+S/Z/R)"
        surf.blit(get_font(12, bold=True).render(tag, True, PALETTE["amber"] if self.editor_dirty else PALETTE["cyan"]), (b.x + 14, b.y + 10))
        rr = pygame.Rect(b.right - 180, b.y + 6, 80, 24)
        sr = pygame.Rect(b.right - 92, b.y + 6, 80, 24)
        draw_game_button(surf, rr, self._tx("▶ Run", "▶ Run"), PALETTE["cyan"], hovered=rr.collidepoint(mpos), font_size=11)
        draw_game_button(surf, sr, self._tx("Save", "Save"), PALETTE["green"], hovered=sr.collidepoint(mpos), font_size=11)
        pygame.draw.line(surf, PALETTE["border"], (b.x, b.y + 36), (b.right, b.y + 36))
        pygame.draw.rect(surf, PALETTE["term_bg"], (b.x, b.y + 37, b.w, b.h - 37))
        ft = get_font(14)
        show_cur = int(self._t * 2) % 2 == 0 and self.active_input == "editor"
        for i in range(24):
            idx = self.ed_scroll + i
            if idx >= len(self.editor_lines):
                break
            y = b.y + 46 + i * 22
            if idx == self.ed_row:
                pygame.draw.rect(surf, (16, 28, 42), (b.x, y - 2, b.w, 22))
            surf.blit(get_font(12).render(f"{idx + 1:03d}", True, PALETTE["cyan"] if idx == self.ed_row else PALETTE["dim"]), (b.x + 8, y + 2))
            ln = self.editor_lines[idx]
            vis_ln = ln[self.ed_hscroll:]
            surf.blit(ft.render(vis_ln, True, PALETTE["text"]), (b.x + 42, y))
            if show_cur and idx == self.ed_row:
                cx = b.x + 42 + ft.size(ln[self.ed_hscroll:self.ed_col])[0]
                pygame.draw.line(surf, PALETTE["green"], (cx, y), (cx, y + 18), 2)

    def _draw_browser(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        bar = pygame.Rect(b.x + 14, b.y + 12, b.w - 28, 30)
        pygame.draw.rect(surf, PALETTE["term_bg"], bar, border_radius=5)
        pygame.draw.rect(surf, PALETTE["cyan"] if self.active_input == "browser" else PALETTE["border_hi"], bar, 1, border_radius=5)
        cur = "_" if self.active_input == "browser" and int(self._t * 2) % 2 == 0 else ""
        surf.blit(get_font(13).render(self.browser_url + cur, True, PALETTE["cyan"]), (bar.x + 10, bar.y + 7))
        for i, ln in enumerate(self.browser_body[:16]):
            surf.blit(get_font(13).render(ln, True, PALETTE["green"]), (b.x + 14, b.y + 60 + i * 22))

    def _draw_netmap(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        fw_col = PALETTE["green"] if self.firewall_blocking else PALETTE["amber"]
        fw_pt = (b.x + 235, b.y + 195)
        bot_pt = (b.x + 88, b.y + 195)
        host_nodes = [
            (b.x + 410, b.y + 82, "10.10.0.1", "gateway.lab", PALETTE["cyan"]),
            (b.x + 560, b.y + 82, "10.10.0.10", "web.lab", PALETTE["cyan"]),
            (b.x + 410, b.y + 165, "10.10.0.20", "api.lab", PALETTE["purple"]),
            (b.x + 560, b.y + 165, "10.10.0.30", "db.lab", PALETTE["green"]),
            (b.x + 410, b.y + 248, "10.10.0.55", "rival.lab", PALETTE["red"]),
            (b.x + 560, b.y + 248, "10.10.0.99", "vault.lab", PALETTE["amber"]),
        ]
        line_col = PALETTE["red"] if (self.attack_active or not self.firewall_blocking) else PALETTE["dim"]
        pygame.draw.line(surf, line_col, bot_pt, fw_pt, 2)
        for hx, hy, _ip, _hn, _col in host_nodes:
            pygame.draw.line(surf, PALETTE["border_hi"], fw_pt, (hx, hy), 1)
        for p in self.pulses:
            px = int(bot_pt[0] + (fw_pt[0] - bot_pt[0]) * p)
            py = int(bot_pt[1] + (fw_pt[1] - bot_pt[1]) * p)
            pygame.draw.circle(surf, PALETTE["red"], (px, py), 6)
            pygame.draw.circle(surf, (255, 220, 220), (px, py), 2)
        ub = pygame.Rect(b.x + 20, b.y + 14, b.w - 40, 16)
        pygame.draw.rect(surf, (18, 24, 34), ub, border_radius=5)
        up_col = PALETTE["green"] if self.uptime > 60 else (PALETTE["amber"] if self.uptime > 30 else PALETTE["red"])
        fw = int(ub.w * self.uptime / 100.0)
        if fw > 0:
            pygame.draw.rect(surf, up_col, (ub.x, ub.y, fw, ub.h), border_radius=5)
        surf.blit(get_font(11, bold=True).render(f"CORP LAB 10.10.0.0/24  ·  6 HOSTS  ·  UPTIME: {self.uptime:.0f}%", True, (8, 12, 18) if self.uptime > 35 else PALETTE["text"]), (ub.x + 10, ub.y + 1))
        for nx, ny, lbl, col in ((bot_pt[0], bot_pt[1], "BOT / SRC", PALETTE["red"]), (fw_pt[0], fw_pt[1], "FIREWALL", fw_col)):
            nr = pygame.Rect(nx - 58, ny - 22, 116, 44)
            pygame.draw.rect(surf, PALETTE["panel_alt"], nr, border_radius=8)
            pygame.draw.rect(surf, col, nr, 2, border_radius=8)
            t = get_font(12, bold=True).render(lbl, True, col)
            surf.blit(t, t.get_rect(center=nr.center))
        for hx, hy, ip, hn, col in host_nodes:
            nr = pygame.Rect(hx - 62, hy - 22, 124, 44)
            pygame.draw.rect(surf, (14, 21, 32), nr, border_radius=7)
            pygame.draw.rect(surf, col, nr, 2, border_radius=7)
            t1 = get_font(11, bold=True).render(hn, True, col)
            t2 = get_font(10).render(ip, True, PALETTE["muted"])
            surf.blit(t1, t1.get_rect(center=(nr.centerx, nr.y + 14)))
            surf.blit(t2, t2.get_rect(center=(nr.centerx, nr.y + 30)))
        surf.blit(get_font(12, bold=True).render(self.netmap_note, True, fw_col), (b.x + 20, b.bottom - 34))

    def _draw_arsenal(self, surf: pygame.Surface, b: pygame.Rect, mpos: tuple[int, int] = (0, 0)) -> None:
        from app.core.arsenal_catalog import TOOLS
        surf.blit(get_font(12, bold=True).render(f"SECURITY ARSENAL ({len(TOOLS)} инструментов)", True, PALETTE["cyan"]), (b.x + 16, b.y + 12))
        pygame.draw.line(surf, PALETTE["border"], (b.x + 236, b.y), (b.x + 236, b.bottom))
        f12 = get_font(12, bold=True)
        for i, t in enumerate(TOOLS[self.arsenal_scroll:self.arsenal_scroll + 18]):
            real_i = self.arsenal_scroll + i
            ry = b.y + 44 + i * 26
            rr = pygame.Rect(b.x + 12, ry, 214, 24)
            sel = real_i == self.arsenal_idx
            if sel or rr.collidepoint(mpos):
                pygame.draw.rect(surf, (22, 36, 52) if sel else (16, 26, 38), rr, border_radius=5)
            surf.blit(f12.render(f"▸ {t.name}" if sel else f"  {t.name}", True, PALETTE["green"] if sel else PALETTE["text"]), (rr.x + 8, rr.y + 4))
        cur = TOOLS[self.arsenal_idx % len(TOOLS)]
        surf.blit(get_font(18, bold=True).render(f"{cur.name}  ·  {cur.level}", True, PALETTE["green"]), (b.x + 254, b.y + 40))
        surf.blit(get_font(12, bold=True).render(cur.stage_ref, True, PALETTE["amber"]), (b.x + 254, b.y + 68))
        y = b.y + 98
        for ln in wrap_text(cur.summary + " " + cur.deep_dive, get_font(13), b.w - 280)[:5]:
            surf.blit(get_font(13).render(ln, True, PALETTE["text"]), (b.x + 254, y))
            y += 22
        y += 12
        surf.blit(get_font(12, bold=True).render("ГЛАВНЫЕ ФЛАГИ:", True, PALETTE["cyan"]), (b.x + 254, y))
        y += 24
        for fl, desc in cur.flags[:6]:
            surf.blit(get_font(12, bold=True).render(fl, True, PALETTE["amber"]), (b.x + 254, y))
            surf.blit(get_font(12).render(f"— {desc[:48]}", True, PALETTE["muted"]), (b.x + 340, y))
            y += 22
        run_r = pygame.Rect(b.x + 250, b.bottom - 54, b.w - 270, 38)
        draw_game_button(surf, run_r, f"▸ Вставить в Terminal: {cur.sample_cmd}", PALETTE["green"], hovered=run_r.collidepoint(mpos), primary=True, font_size=12)

    def _draw_vex(self, surf: pygame.Surface, b: pygame.Rect) -> None:
        ib = pygame.Rect(b.x + 14, b.y + 12, b.w - 28, 32)
        pygame.draw.rect(surf, PALETTE["term_bg"], ib, border_radius=5)
        pygame.draw.rect(surf, PALETTE["cyan"], ib, 1, border_radius=5)
        surf.blit(get_font(13).render(f"Search RAG: {self.vex_query}_", True, PALETTE["text"]), (ib.x + 10, ib.y + 8))
        for i, ln in enumerate(self.vex_results[:16]):
            col = PALETTE["amber"] if ln.startswith("[") else PALETTE["text"]
            surf.blit(get_font(12).render(ln, True, col), (b.x + 14, b.y + 58 + i * 21))

    def _draw_shop(self, surf: pygame.Surface, b: pygame.Rect, mpos: tuple[int, int] = (0, 0)) -> None:
        cr = int(self.engine.db.get_room_state().get("credits", 0))
        owned = get_owned_items(self.engine.db)
        surf.blit(get_font(15, bold=True).render(f"ATX-SHOP  ·  Balance: {cr} CR", True, PALETTE["amber"]), (b.x + 20, b.y + 14))
        pygame.draw.line(surf, PALETTE["border"], (b.x, b.y + 44), (b.right, b.y + 44))
        for i, it in enumerate(SHOP_ITEMS):
            ry = b.y + 52 + i * 56
            card = pygame.Rect(b.x + 16, ry, b.w - 32, 46)
            pygame.draw.rect(surf, (16, 24, 36), card, border_radius=7)
            pygame.draw.rect(surf, PALETTE["green"] if it.id in owned else PALETTE["border_hi"], card, 1, border_radius=7)
            surf.blit(get_font(13, bold=True).render(it.title, True, PALETTE["text"]), (card.x + 14, card.y + 6))
            surf.blit(get_font(11).render(it.desc, True, PALETTE["muted"]), (card.x + 14, card.y + 25))
            btn_r = pygame.Rect(b.right - 134, ry + 6, 114, 34)
            if it.id in owned:
                lbl = "Wear" if it.id.startswith("hoodie_") else "Owned"
                draw_game_button(surf, btn_r, lbl, PALETTE["green"], hovered=btn_r.collidepoint(mpos), font_size=11)
            else:
                can = cr >= it.cost_cr
                draw_game_button(surf, btn_r, f"Buy {it.cost_cr} CR", PALETTE["amber"] if can else PALETTE["dim"], hovered=btn_r.collidepoint(mpos) and can, primary=can, font_size=11)

    def _draw_mail(self, surf: pygame.Surface, b: pygame.Rect, mpos: tuple[int, int] = (0, 0)) -> None:
        from app.core.story_arc import is_chapter_unlocked
        ch_idx, choices = get_story_state(self.engine.db)
        c = STORY_CHAPTERS[ch_idx]
        done_all = len(choices) >= len(STORY_CHAPTERS)
        unlocked, left = is_chapter_unlocked(self.engine.db, ch_idx)
        surf.blit(get_font(14, bold=True).render(f"CHAPTER {ch_idx + 1}/{len(STORY_CHAPTERS)}  ·  From: {c.sender}", True, PALETTE["cyan"]), (b.x + 20, b.y + 18))
        surf.blit(get_font(16, bold=True).render(c.subject if unlocked or done_all else "🔒 Следующее письмо закрыто", True, PALETTE["green"] if unlocked or done_all else PALETTE["amber"]), (b.x + 20, b.y + 46))
        pygame.draw.line(surf, PALETTE["border"], (b.x + 20, b.y + 78), (b.right - 20, b.y + 78))
        if done_all:
            surf.blit(get_font(14, bold=True).render("✓ PROTOCOL: ZERO story complete!", True, PALETTE["green"]), (b.x + 20, b.y + 120))
            return
        if not unlocked:
            surf.blit(get_font(14, bold=True).render(f"Чтобы открыть главу {ch_idx + 1}, пройди ещё {left} миссию(й).", True, PALETTE["amber"]), (b.x + 20, b.y + 114))
            surf.blit(get_font(13).render("Открой Terminal → missions → start 01 → verify", True, PALETTE["cyan"]), (b.x + 20, b.y + 150))
            surf.blit(get_font(13).render("Не знаешь команды? Введи:  basics  или  explain cat", True, PALETTE["muted"]), (b.x + 20, b.y + 182))
            return
        y = b.y + 96
        for ln in wrap_text(c.body, get_font(14), b.w - 40)[:5]:
            surf.blit(get_font(14).render(ln, True, PALETTE["text"]), (b.x + 20, y))
            y += 24
        for num, y_off, text in ((1, 210, c.choice1), (2, 260, c.choice2)):
            cr = pygame.Rect(b.x + 20, b.y + y_off, b.w - 40, 38)
            draw_game_button(surf, cr, f"[{num}]  {text}", PALETTE["cyan"] if num == 1 else PALETTE["amber"], hovered=cr.collidepoint(mpos), primary=(num == 1), font_size=12)
        surf.blit(get_font(12).render(f"Reward: +{c.xp_bonus} XP  ·  +{c.cr_bonus} CR", True, PALETTE["muted"]), (b.x + 20, b.y + 320))

    def _draw_guide(self, surf: pygame.Surface, b: pygame.Rect, mpos: tuple[int, int] = (0, 0)) -> None:
        m = self.engine.active_mission
        if not m:
            return
        # 4 full-content tabs!
        tab_defs = (
            ("step", self._tx("Шаг", "Step")),
            ("theory", self._tx("Теория", "Theory")),
            ("example", self._tx("Пример", "Example")),
            ("life", self._tx("Жизнь", "Life")),
        )
        tw = (b.w - 36) // 4
        for i, (tid, lbl) in enumerate(tab_defs):
            tr = pygame.Rect(b.x + 18 + i * tw, b.y + 12, tw - 4, 28)
            draw_game_button(surf, tr, lbl, PALETTE["cyan"], hovered=tr.collidepoint(mpos), primary=self.guide_tab == tid, font_size=11)

        if self.guide_tab != "step":
            blocks = m.blocks or {}
            content = {
                "theory": blocks.get("simple") or m.goal_zero or m.summary,
                "example": blocks.get("examples") or (m.hints[0] if m.hints else m.summary),
                "life": blocks.get("real_life") or m.summary,
            }[self.guide_tab]
            y = b.y + 56
            for ln in wrap_text(strip_md(content), get_font(13), b.w - 36)[:21]:
                surf.blit(get_font(13).render(ln, True, PALETTE["text"]), (b.x + 18, y))
                y += 22
        else:
            steps = self._current_steps()
            done_here = self.step_idx in self.done_steps
            surf.blit(get_font(15, bold=True).render(f"M{m.number:03d}  ·  Шаг {self.step_idx + 1} / {len(steps)}", True, PALETTE["amber"]), (b.x + 18, b.y + 52))
            pb = pygame.Rect(b.x + 18, b.y + 78, b.w - 36, 10)
            pygame.draw.rect(surf, (18, 28, 42), pb, border_radius=5)
            fw = int(pb.w * len(self.done_steps) / max(1, len(steps)))
            if fw > 0:
                pygame.draw.rect(surf, PALETTE["green"], (pb.x, pb.y, fw, pb.h), border_radius=5)

            why = strip_md((m.blocks.get("simple") if m.blocks else "") or m.summary).strip()
            y = b.y + 98
            for ln in wrap_text(why, get_font(13), b.w - 36)[:4]:
                surf.blit(get_font(13).render(ln, True, PALETTE["muted"]), (b.x + 18, y))
                y += 21

            s_box = pygame.Rect(b.x + 14, b.y + 190, b.w - 28, 118)
            pygame.draw.rect(surf, (16, 24, 36), s_box, border_radius=8)
            pygame.draw.rect(surf, PALETTE["green"] if done_here else PALETTE["border_hi"], s_box, 1, border_radius=8)
            draw_corner_ticks(surf, s_box, PALETTE["green"] if done_here else PALETTE["cyan"], length=8, thickness=1)
            surf.blit(get_font(12, bold=True).render(self._tx("✓ ШАГ ВЫПОЛНЕН", "✓ STEP DONE") if done_here else self._tx("ЧТО СДЕЛАТЬ ПРЯМО СЕЙЧАС", "DO THIS NOW"), True, PALETTE["green"]), (s_box.x + 14, s_box.y + 12))
            sy = s_box.y + 40
            for ln in wrap_text(strip_md(steps[self.step_idx]), get_font(14), s_box.w - 28)[:3]:
                surf.blit(get_font(14).render(ln, True, PALETTE["text"]), (s_box.x + 14, sy))
                sy += 23

            cmd = self._step_cmd(steps[self.step_idx])
            pr = pygame.Rect(b.x + 18, b.y + 322, b.w - 36, 38)
            draw_game_button(surf, pr, f"▸  Paste: {cmd}" if cmd else "Выполни шаг", PALETTE["cyan"], hovered=pr.collidepoint(mpos), font_size=13)

            hr = pygame.Rect(b.x + 18, b.y + 372, b.w - 36, 34)
            draw_game_button(surf, hr, self._tx("▾  Скрыть подсказку", "▾  Hide hint") if self.hint_open else self._tx("▸  Показать подсказку", "▸  Show hint"), PALETTE["amber"], hovered=hr.collidepoint(mpos), font_size=12)
            if self.hint_open and m.hints:
                ht = strip_md(m.hints[min(self.step_idx, len(m.hints) - 1)])
                hy = hr.bottom + 10
                for ln in wrap_text(ht, get_font(13), b.w - 36)[:4]:
                    surf.blit(get_font(13).render(ln, True, PALETTE["text"]), (b.x + 18, hy))
                    hy += 20
            elif cmd:
                from app.core.basics_ru import explain_command_line
                pairs = explain_command_line(cmd)
                if pairs:
                    eb = pygame.Rect(b.x + 14, hr.bottom + 10, b.w - 28, 28 + len(pairs) * 21)
                    pygame.draw.rect(surf, (11, 18, 28), eb, border_radius=6)
                    pygame.draw.rect(surf, PALETTE["border"], eb, 1, border_radius=6)
                    surf.blit(get_font(11, bold=True).render("РАЗБОР КОМАНД ЭТОГО ШАГА:", True, PALETTE["cyan"]), (eb.x + 12, eb.y + 6))
                    for i, (tok, mean) in enumerate(pairs):
                        ey = eb.y + 24 + i * 21
                        surf.blit(get_font(12, bold=True).render(tok, True, PALETTE["amber"]), (eb.x + 12, ey))
                        tx_x = eb.x + 16 + max(58, get_font(12, bold=True).size(tok)[0] + 6)
                        surf.blit(get_font(12).render(f"— {mean[:40]}", True, PALETTE["text"]), (tx_x, ey))

            for r, lbl, acc in (
                (pygame.Rect(b.x + 18, b.bottom - 52, 74, 36), "←", PALETTE["muted"]),
                (pygame.Rect(b.x + 102, b.bottom - 52, 74, 36), "→", PALETTE["muted"]),
            ):
                draw_game_button(surf, r, lbl, acc, hovered=r.collidepoint(mpos), font_size=12)

        if self.verify_msg:
            surf.blit(get_font(13, bold=True).render(self.verify_msg, True, PALETTE["green"] if self.verify_ok else PALETTE["red"]), (b.x + 18, b.bottom - 84))
        vr = pygame.Rect(b.right - 160, b.bottom - 52, 142, 36)
        draw_game_button(surf, vr, self._tx("✓  Проверить", "✓  Verify"), PALETTE["green"], hovered=vr.collidepoint(mpos), primary=True, font_size=12)

    def _draw_missions(self, surf: pygame.Surface, b: pygame.Rect, mpos: tuple[int, int] = (0, 0)) -> None:
        stages = self._all_stages()
        st = stages[self.stage_idx % len(stages)]
        prog = self.engine.db.get_all_progress()
        done_cnt = sum(1 for m in st.modules if prog.get(m.id, {}).get("status") == "completed")
        prev_r = pygame.Rect(b.x + 16, b.y + 12, 42, 30)
        next_r = pygame.Rect(b.right - 58, b.y + 12, 42, 30)
        draw_game_button(surf, prev_r, "◀", PALETTE["cyan"], hovered=prev_r.collidepoint(mpos), font_size=12)
        draw_game_button(surf, next_r, "▶", PALETTE["cyan"], hovered=next_r.collidepoint(mpos), font_size=12)
        hdr = f"Stage {st.id}/{len(stages)}: {st.title[:38]}  ({done_cnt}/{len(st.modules)})"
        t = get_font(14, bold=True).render(hdr, True, PALETTE["cyan"])
        surf.blit(t, t.get_rect(center=(b.centerx, b.y + 27)))
        pygame.draw.line(surf, PALETTE["border"], (b.x, b.y + 50), (b.right, b.y + 50))
        vis = st.modules[self.missions_scroll:self.missions_scroll + 16]
        for i, m in enumerate(vis):
            ry = b.y + 58 + i * 32
            rr = pygame.Rect(b.x + 14, ry, b.w - 28, 28)
            if rr.collidepoint(mpos):
                pygame.draw.rect(surf, (20, 34, 52), rr, border_radius=5)
                pygame.draw.rect(surf, PALETTE["cyan"], rr, 1, border_radius=5)
            done = prog.get(m.id, {}).get("status") == "completed"
            col = PALETTE["green"] if done else PALETTE["text"]
            mark = "✓" if done else "○"
            surf.blit(get_font(13).render(f"{mark} #{m.number:03d}  {m.title[:56]}", True, col), (rr.x + 10, rr.y + 6))
            surf.blit(get_font(11, bold=True).render(f"{m.xp} XP", True, PALETTE["amber"]), (rr.right - 64, rr.y + 7))
