"""Main ATX-OS PySide6 window uniting Roadmap, Theory, Terminal, Code IDE and VEX Mentor."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.config import (
    APP_NAME,
    APP_SUBTITLE,
    DIFFICULTY_MODES,
    OS_LABEL,
    PALETTE,
    get_rank_for_xp,
)
from app.core.ambient import TRACKS as AMBIENT_TRACKS, AmbientPlayer
from app.core.database import Database
from app.core.i18n import i18n, t
from app.core.life import TIME_LABELS, compute_room_unlocks, next_time_of_day
from app.core.mentor import VexMentor
from app.core.mission_loader import MissionLoader
from app.core.models import Mission
from app.core.opsec import evaluate_command_opsec
from app.core.practice_generator import PracticeGenerator, PracticeTask
from app.core.rag_engine import RagEngine
from app.core.runner import LabRunner, docker_available
from app.core.sound_fx import SoundFX
from app.ui.arsenal_view import ArsenalView
from app.ui.bounty_view import SAMPLE_CONTRACTS, BountyView
from app.ui.character_dialog import CharacterCreationDialog
from app.ui.code_editor import CodeEditorWidget
from app.ui.command_palette import CommandPaletteDialog
from app.ui.desktop_os import ATXDesktopWidget
from app.ui.defense_view import DefenseView
from app.ui.detection_lab_view import DetectionLabView
from app.ui.diagnostics_view import DiagnosticsView
from app.ui.evidence_board_view import EvidenceBoardView
from app.ui.killchain_view import KillChainView
from app.ui.mentor_widget import MentorWidget
from app.ui.mission_guide_widget import MissionGuideWidget
from app.ui.narrative_view import DEFAULT_NPCS, NarrativeView
from app.ui.opsec_view import OpsecView
from app.ui.osint_phishing_view import OsintPhishingView
from app.ui.overlays import RankUpBanner, TitleOverlay, animate_progress_bar, shake_widget
from app.ui.practice_view import PracticeView
from app.ui.roadmap_view import RoadmapView
from app.ui.room_view import RoomView
from app.ui.settings_dialog import SettingsDialog
from app.ui.stride_view import StrideView
from app.theme import build_stylesheet
from app.ui.terminal_widget import TerminalWidget
from app.ui.theory_view import TheoryView
from app.ui.toast import ToastBanner
from app.ui.toolkit_view import TOOLKIT_DIR, ToolkitView


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — {APP_SUBTITLE} [{OS_LABEL}]")
        self.resize(1360, 840)

        self.db = Database()
        self.loader = MissionLoader()
        self.runner = LabRunner()
        self.rag = RagEngine()
        if self.rag.get_stats()["total"] == 0:
            self.rag.reindex_all(self.loader)
        self.mentor = VexMentor(self.rag)
        self.practice = PracticeGenerator()
        self.ambient = AmbientPlayer()
        self._active_bounty_id: str | None = None
        self.db.sync_modules_catalog(self.loader.get_all_cards())
        sess = int(self.db.get_meta("session_num", "0") or 0) + 1
        self.db.set_meta("session_num", str(sess))
        # Seed initial bounty contracts once
        if not self.db.get_bounties():
            for cid, cli, tit, sto, cat, diff, cr, rep in SAMPLE_CONTRACTS:
                self.db.upsert_bounty({"contract_id": cid, "client": cli, "title": tit, "story": sto, "category": cat, "difficulty": diff, "reward_cr": cr, "reward_rep": rep})
        # Seed NPCs & initial world news once
        if not self.db.get_npcs():
            for nid, nm, rl, tr, md, msg in DEFAULT_NPCS:
                self.db.upsert_npc(nid, nm, rl, tr, md, msg)
        if not self.db.get_world_news(1):
            self.db.add_world_news("ATX-OS запущен", "Добро пожаловать на учебный полигон! Начни с модуля #001 или загляни в Arsenal.", "WELCOME")

        self.active_mission: Mission | None = None
        self.active_workspace: Path | None = None
        self.last_error: str = ""
        self._difficulty: str = self.db.get_profile().get("difficulty", "zero")
        self._gfx_mode: str = self.db.get_meta("gfx_mode", "full") or "full"
        saved_lang = self.db.get_setting("language", "ru") or "ru"
        i18n.set_language(saved_lang)
        i18n.language_changed.connect(self._on_language_changed)
        self._last_rank_title: str = get_rank_for_xp(int(self.db.get_profile().get("xp", 0)))[0]
        self.sound = SoundFX(enabled=bool(self.db.get_character().get("sound_enabled", 1)))
        self._in_room: bool = False

        self._build_ui()
        self._refresh_profile_bar()
        self._refresh_roadmap()
        self._refresh_room()

        # Load last active module or m01
        active_id = self.db.get_profile().get("active_module_id", "m01_files_and_paths")
        self.select_module(active_id, switch_to_theory=False)

        # Gentle needs decay timer (every 30s, minimal CPU)
        self._needs_timer = QTimer(self)
        self._needs_timer.timeout.connect(self._tick_needs)
        self._needs_timer.start(30_000)

        # Keyboard shortcuts: Esc (Room), Ctrl+K (Command Palette), Ctrl+1..6 (Panels), Ctrl+Enter (Run & Verify)
        self._esc_shortcut = QShortcut(QKeySequence("Escape"), self)
        self._esc_shortcut.activated.connect(self._on_escape_pressed)
        self._palette_shortcut = QShortcut(QKeySequence("Ctrl+K"), self)
        self._palette_shortcut.activated.connect(self.open_command_palette)
        self._run_shortcut = QShortcut(QKeySequence("Ctrl+Return"), self)
        self._run_shortcut.activated.connect(lambda: self._verify_code(self.code_editor.get_code()) if self.stack.currentIndex() == 3 else None)
        self._num_shortcuts = []
        for idx_s in range(6):
            sc = QShortcut(QKeySequence(f"Ctrl+{idx_s + 1}"), self)
            sc.activated.connect(lambda i=idx_s: self.switch_page(i))
            self._num_shortcuts.append(sc)
        self._zen_shortcut = QShortcut(QKeySequence("F11"), self)
        self._zen_shortcut.activated.connect(self.toggle_zen_mode)
        self._zen_shortcut2 = QShortcut(QKeySequence("Ctrl+Shift+F"), self)
        self._zen_shortcut2.activated.connect(self.toggle_zen_mode)
        self.toast = ToastBanner(self)

        # Honor "Быстрый вход (сразу в терминал)" setting
        self.room_view.canvas.set_gfx_mode(self._gfx_mode)
        self.rank_banner = RankUpBanner(self)
        self.title_overlay = TitleOverlay(self)
        self.title_overlay.continue_clicked.connect(self._dismiss_title_continue)
        self.title_overlay.new_career_clicked.connect(self._dismiss_title_new_career)
        self.title_overlay.quick_lab_clicked.connect(self._dismiss_title_quick_lab)
        self.title_overlay.language_toggle_clicked.connect(self._toggle_language)

        if bool(self.db.get_character().get("quick_start", 0)):
            self.title_overlay.setVisible(False)
            self.enter_atx_os(play_sound=False)
        else:
            self.enter_room(play_stand_up=False)
            self.title_overlay.setGeometry(self.rect())
            self.title_overlay.raise_()

    def _build_ui(self) -> None:
        self.outer_stack = QStackedWidget()
        self.setCentralWidget(self.outer_stack)

        # Outer page 0: Living Room View
        self.room_view = RoomView()
        self.room_view.enter_workspace_requested.connect(lambda: self.enter_atx_os(play_sound=True))
        self.room_view.action_triggered.connect(self._handle_room_action)
        self.room_view.edit_character_requested.connect(self.open_character_editor)
        self.outer_stack.addWidget(self.room_view)

        # Outer page 1: ATX-OS Workspace
        atx_page = QWidget()
        main_v = QVBoxLayout(atx_page)
        main_v.setContentsMargins(0, 0, 0, 0)
        main_v.setSpacing(0)

        # Top Bar (minimalist, anti-clutter)
        topbar = QFrame()
        topbar.setObjectName("topbar")
        topbar.setFixedHeight(50)
        tb = QHBoxLayout(topbar)
        tb.setContentsMargins(12, 4, 12, 4)
        tb.setSpacing(10)

        palette_btn = QPushButton("⌘ Ctrl+K")
        palette_btn.setToolTip("Палитра команд и быстрый поиск по всем 253 урокам")
        palette_btn.clicked.connect(self.open_command_palette)
        tb.addWidget(palette_btn)

        self.active_lbl = QLabel("Миссия: —")
        self.active_lbl.setStyleSheet("font-weight: bold; font-size: 12px;")
        tb.addWidget(self.active_lbl)

        self.diff_combo = QComboBox()
        self.diff_combo.setToolTip("Адаптивный режим сложности")
        self.diff_combo.setFixedWidth(135)
        for key in ("zero", "bachelor", "master"):
            self.diff_combo.addItem(DIFFICULTY_MODES[key]["short"].upper(), key)
        idx = self.diff_combo.findData(self._difficulty)
        if idx >= 0:
            self.diff_combo.setCurrentIndex(idx)
        self.diff_combo.currentIndexChanged.connect(self._on_difficulty_changed)
        tb.addWidget(self.diff_combo)

        tb.addStretch()

        # Layout Presets
        for label, preset in (("Learn", "learn"), ("Hack", "hack"), ("Defend", "defend"), ("Cozy", "cozy")):
            pb = QPushButton(label)
            pb.setObjectName("presetBtn")
            pb.setToolTip(f"Пресет раскладки: {label}")
            pb.clicked.connect(lambda _=False, pr=preset: self.apply_layout_preset(pr))
            tb.addWidget(pb)

        self.needs_mini_lbl = QLabel("⚡88% · 🎯84%")
        self.needs_mini_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 11px;")
        tb.addWidget(self.needs_mini_lbl)

        self.rank_lbl = QLabel("0 XP")
        self.rank_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-size: 11px; font-weight: bold; padding-right: 4px;")
        tb.addWidget(self.rank_lbl)

        self.xp_bar = QProgressBar()
        self.xp_bar.setFixedWidth(108)
        self.xp_bar.setFixedHeight(14)
        self.xp_bar.setTextVisible(True)
        tb.addWidget(self.xp_bar)

        zen_btn = QPushButton("⛶")
        zen_btn.setObjectName("topbarIcon")
        zen_btn.setToolTip("Режим фокуса / Zen Mode (F11)")
        zen_btn.setFixedWidth(32)
        zen_btn.clicked.connect(self.toggle_zen_mode)
        tb.addWidget(zen_btn)

        room_btn = QPushButton("⌂")
        room_btn.setObjectName("topbarIcon")
        room_btn.setToolTip("Вернуться в комнату (ESC)")
        room_btn.setFixedWidth(32)
        room_btn.clicked.connect(lambda: self.enter_room(play_stand_up=True))
        tb.addWidget(room_btn)

        settings_btn = QPushButton("⚙")
        settings_btn.setObjectName("topbarIcon")
        settings_btn.setToolTip("Настройки, темы оформления, Local RAG и персонаж")
        settings_btn.setFixedWidth(32)
        settings_btn.clicked.connect(self.open_settings)
        tb.addWidget(settings_btn)

        main_v.addWidget(topbar)

        # Body: VS Code-style narrow Activity Bar + (Sub-nav strip + Stack)
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self._groups: list[tuple[str, str, str, list[tuple[str, int]]]] = [
            ("learn", "◈", "Обучение (Learn)", [("Roadmap", 0), ("Theory", 1), ("Endless Labs", 5), ("Weak Spots", 9)]),
            ("workspace", "⌘", "Рабочая среда (Workspace)", [("Terminal", 2), ("Code IDE", 3), ("My Toolkit", 8)]),
            ("sec", "🛡", "Security Lab", [("Arsenal", 6), ("Live Defense", 12), ("Sigma", 13), ("STRIDE", 14), ("OSINT", 15), ("OPSEC", 16), ("Kill Chain", 17)]),
            ("ops", "◎", "Операции (Operations)", [("Evidence Board", 7), ("Bounty Board", 10), ("Mail & News", 11)]),
        ]
        self._page_to_group: dict[int, int] = {}
        for g_idx, (_, _, _, items) in enumerate(self._groups):
            for _, p_idx in items:
                self._page_to_group[p_idx] = g_idx
        self._active_group_idx = 0
        self._zen_mode = False

        self.activity_bar = QFrame()
        self.activity_bar.setObjectName("activityBar")
        self.activity_bar.setFixedWidth(52)
        ab = QVBoxLayout(self.activity_bar)
        ab.setContentsMargins(0, 8, 0, 8)
        ab.setSpacing(4)

        room_act = QPushButton("⌂")
        room_act.setObjectName("activityBtn")
        room_act.setToolTip("Комната оператора (Room View)")
        room_act.clicked.connect(lambda: self.enter_room(play_stand_up=True))
        ab.addWidget(room_act)

        self.group_buttons: list[QPushButton] = []
        for g_idx, (_, icon, tip, _) in enumerate(self._groups):
            gb = QPushButton(icon)
            gb.setObjectName("activityBtn")
            gb.setToolTip(tip)
            gb.clicked.connect(lambda _=False, gi=g_idx: self._select_group(gi))
            ab.addWidget(gb)
            self.group_buttons.append(gb)

        ab.addStretch()

        vex_act = QPushButton("✦")
        vex_act.setObjectName("activityBtn")
        vex_act.setToolTip("Наставник VEX (Local RAG)")
        vex_act.clicked.connect(lambda: self.switch_page(4))
        ab.addWidget(vex_act)
        self._vex_act_btn = vex_act

        set_act = QPushButton("⚙")
        set_act.setObjectName("activityBtn")
        set_act.setToolTip("Настройки и темы оформления")
        set_act.clicked.connect(self.open_settings)
        ab.addWidget(set_act)

        body.addWidget(self.activity_bar)

        # Right column: compact sub-nav pill strip + stacked views
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(0)

        self.subnav_bar = QFrame()
        self.subnav_bar.setObjectName("subnavBar")
        self.subnav_bar.setFixedHeight(38)
        self.subnav_layout = QHBoxLayout(self.subnav_bar)
        self.subnav_layout.setContentsMargins(10, 4, 10, 4)
        self.subnav_layout.setSpacing(6)
        right_col.addWidget(self.subnav_bar)

        self.nav_buttons: list[QPushButton] = []
        self.stats_side = QLabel("")  # kept for compatibility with _refresh_profile_bar

        # Pages
        self.stack = QStackedWidget()
        right_col.addWidget(self.stack, 1)
        body.addLayout(right_col, 1)
        self.roadmap_view = RoadmapView()
        self.theory_view = TheoryView()
        self.terminal_widget = TerminalWidget()
        self.code_editor = CodeEditorWidget()
        self.mentor_widget = MentorWidget()
        self.practice_view = PracticeView()
        self.arsenal_view = ArsenalView()
        self.evidence_view = EvidenceBoardView()
        self.toolkit_view = ToolkitView()
        self.diagnostics_view = DiagnosticsView()
        self.bounty_view = BountyView()
        self.narrative_view = NarrativeView()
        self.defense_view = DefenseView()
        self.defense_view.set_difficulty(self._difficulty)
        self.detection_view = DetectionLabView()
        self.stride_view = StrideView()
        self.osint_view = OsintPhishingView()
        self.opsec_view = OpsecView()
        self.killchain_view = KillChainView()

        self.roadmap_view.module_selected.connect(lambda mid: self.select_module(mid, switch_to_theory=True))
        self.terminal_widget.verify_requested.connect(self._verify_from_terminal)
        self.terminal_widget.send_evidence_requested.connect(self._send_to_evidence_board)
        self.terminal_widget.cmd_input.textEdited.connect(lambda _: self.sound.play("key"))
        self.code_editor.run_requested.connect(self._run_code)
        self.code_editor.verify_requested.connect(self._verify_code)
        self.code_editor.reset_requested.connect(self._reset_starter_code)
        self.code_editor.save_toolkit_requested.connect(self._save_to_toolkit)
        self.code_editor.code_changed.connect(self._autosave_code)
        self.mentor_widget.bind_callbacks(
            self._mentor_ask,
            self._mentor_hint,
            self._mentor_explain_last_error,
            self._mentor_remind_theory,
            self._mentor_tools_cheatsheet,
        )
        self.mentor_widget.source_clicked.connect(self._on_rag_source_clicked)
        self.practice_view.generate_requested.connect(self._generate_practice)
        self.practice_view.verify_requested.connect(self._verify_practice)
        self.arsenal_view.tool_practiced.connect(self._on_tool_practiced)
        self.evidence_view.board_saved.connect(lambda bid, n, e: self.db.save_evidence_board(bid, n, e))
        self.evidence_view.report_submitted.connect(self._on_incident_report_submitted)
        self.toolkit_view.script_executed.connect(self._on_toolkit_executed)
        self.diagnostics_view.flash_drill_requested.connect(self._launch_flash_drill)
        self.bounty_view.contract_started.connect(self._start_bounty_contract)
        self.bounty_view.upgrade_bought.connect(self._buy_upgrade)
        self.bounty_view.generate_bounty_requested.connect(self._generate_new_bounty)
        self.narrative_view.choice_made.connect(self._on_story_choice)
        self.defense_view.defense_finished.connect(self._on_defense_finished)
        self.detection_view.rule_evaluated.connect(self._on_sigma_evaluated)
        self.stride_view.node_scored.connect(self._on_stride_scored)
        self.osint_view.case_evaluated.connect(self._on_osint_evaluated)
        self.osint_view.send_evidence_requested.connect(self._send_to_evidence_board)
        self.killchain_view.stage_advanced.connect(self._on_killchain_advanced)

        self.stack.addWidget(self.roadmap_view)
        self.stack.addWidget(self.theory_view)
        self.stack.addWidget(self.terminal_widget)
        self.stack.addWidget(self.code_editor)
        self.stack.addWidget(self.mentor_widget)
        self.stack.addWidget(self.practice_view)
        self.stack.addWidget(self.arsenal_view)
        self.stack.addWidget(self.evidence_view)
        self.stack.addWidget(self.toolkit_view)
        self.stack.addWidget(self.diagnostics_view)
        self.stack.addWidget(self.bounty_view)
        self.stack.addWidget(self.narrative_view)
        self.stack.addWidget(self.defense_view)
        self.stack.addWidget(self.detection_view)
        self.stack.addWidget(self.stride_view)
        self.stack.addWidget(self.osint_view)
        self.stack.addWidget(self.opsec_view)
        self.stack.addWidget(self.killchain_view)

        self.arsenal_view.set_progress(self.db.get_tools_progress())
        en, ee = self.db.load_evidence_board(self.evidence_view.board_id)
        self.evidence_view.load_board(en, ee)
        self._refresh_meta_views()

        # Seed initial Endless Labs task
        pstats = self.db.get_practice_summary()
        self.practice_view.update_stats(pstats["solved"], pstats["total"])
        self._generate_practice("linux_logs")

        main_v.addLayout(body, 1)

        # Real Virtual OS Desktop (replaces flat HTML dashboard)
        self.desktop = ATXDesktopWidget()
        self.desktop.stand_up_requested.connect(lambda: self.enter_room(play_stand_up=True))
        self.desktop.language_toggle_requested.connect(self._toggle_language)
        self.desktop.settings_requested.connect(self.open_settings)
        self.desktop.palette_requested.connect(self.open_command_palette)

        self.mission_guide = MissionGuideWidget()
        self.mission_guide.insert_command_requested.connect(self._insert_guide_cmd)
        self.mission_guide.verify_requested.connect(self._verify_from_terminal)
        self.mission_guide.open_full_theory_requested.connect(lambda: self.desktop.open_app("theory"))
        self.terminal_widget.command_executed.connect(self.mission_guide.on_terminal_command)

        self._page_to_app_id = {
            0: "missions", 1: "theory", 2: "terminal", 3: "ide", 4: "vex",
            5: "endless", 6: "arsenal", 7: "evidence", 8: "toolkit", 9: "weak",
            10: "bounty", 11: "mail", 12: "defense", 13: "sigma", 14: "stride",
            15: "osint", 16: "opsec", 17: "killchain",
        }
        for app_id, title, widget in (
            ("terminal", ">_ Terminal", self.terminal_widget),
            ("guide", "◈ Mission Guide", self.mission_guide),
            ("ide", "</> Code IDE", self.code_editor),
            ("missions", "◈ Missions / Courses", self.roadmap_view),
            ("theory", "📘 Full Theory", self.theory_view),
            ("vex", "✦ VEX Notes (Local RAG)", self.mentor_widget),
            ("endless", "∞ Endless Labs", self.practice_view),
            ("arsenal", "⇄ Arsenal / Proxy", self.arsenal_view),
            ("defense", "◉ NetMap / Live Defense", self.defense_view),
            ("evidence", "📌 Evidence Board", self.evidence_view),
            ("toolkit", "⌂ Files / My Toolkit", self.toolkit_view),
            ("weak", "⚡ Weak Spots", self.diagnostics_view),
            ("bounty", "✉ Bounty Board", self.bounty_view),
            ("mail", "📰 Mail & ATX-News", self.narrative_view),
            ("sigma", "🛡 Detection (Sigma)", self.detection_view),
            ("stride", "⬡ STRIDE Modeling", self.stride_view),
            ("osint", "⌕ OSINT & Phishing", self.osint_view),
            ("opsec", "◌ OPSEC Trace Log", self.opsec_view),
            ("killchain", "⛓ Kill Chain", self.killchain_view),
        ):
            self.desktop.register_app(app_id, title, widget)

        # Replace outer page 1 with the real ATX-OS Desktop (keep legacy container hidden so compat labels stay alive)
        self._legacy_atx_page = atx_page
        self.outer_stack.removeWidget(atx_page)
        atx_page.hide()
        self.outer_stack.addWidget(self.desktop)
        self.statusBar().setVisible(False)

        # Status bar + Mini Lo-Fi / Ambient player
        sb_bar = self.statusBar()
        sb_bar.setStyleSheet(
            f"background-color: {PALETTE['panel']}; color: {PALETTE['text_muted']}; "
            f"border-top: 1px solid {PALETTE['border']}; font-size: 11px;"
        )
        sb_bar.showMessage("ATX-OS инициализирован. Выбери модуль на Roadmap или начни с #001.")

        amb_lbl = QLabel("♪ Эмбиент:")
        amb_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 11px;")
        self.amb_combo = QComboBox()
        self.amb_combo.setMinimumWidth(130)
        for key, label in AMBIENT_TRACKS:
            self.amb_combo.addItem(label, key)
        self.amb_combo.currentIndexChanged.connect(lambda: self.ambient.set_track(str(self.amb_combo.currentData())))
        self.amb_slider = QSlider(Qt.Orientation.Horizontal)
        self.amb_slider.setRange(0, 100)
        self.amb_slider.setValue(35)
        self.amb_slider.setFixedWidth(75)
        self.amb_slider.valueChanged.connect(lambda v: self.ambient.set_volume(v / 100.0))
        self.amb_mute = QPushButton("🔊")
        self.amb_mute.setCheckable(True)
        self.amb_mute.setFixedWidth(28)
        self.amb_mute.toggled.connect(self._toggle_ambient_mute)
        sb_bar.addPermanentWidget(amb_lbl)
        sb_bar.addPermanentWidget(self.amb_combo)
        sb_bar.addPermanentWidget(self.amb_slider)
        sb_bar.addPermanentWidget(self.amb_mute)

        self.switch_page(0)

    def _select_group(self, g_idx: int) -> None:
        self._active_group_idx = g_idx
        self._rebuild_subnav()
        items = self._groups[g_idx][3]
        if items:
            self.switch_page(items[0][1])

    def _rebuild_subnav(self) -> None:
        while self.subnav_layout.count():
            it = self.subnav_layout.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        self.nav_buttons = []
        current_p = self.stack.currentIndex()
        _, _, g_label, items = self._groups[self._active_group_idx]
        lbl = QLabel(f"{g_label}:")
        lbl.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 11px; margin-right: 4px;")
        self.subnav_layout.addWidget(lbl)
        for text, p_idx in items:
            btn = QPushButton(text)
            btn.setObjectName("subnavBtn")
            btn.setProperty("active", "true" if p_idx == current_p else "false")
            btn.clicked.connect(lambda _=False, i=p_idx: self.switch_page(i))
            self.subnav_layout.addWidget(btn)
            self.nav_buttons.append(btn)
        self.subnav_layout.addStretch()

        for gi, gb in enumerate(self.group_buttons):
            gb.setProperty("active", "true" if (gi == self._active_group_idx and current_p != 4) else "false")
            gb.style().unpolish(gb)
            gb.style().polish(gb)
        self._vex_act_btn.setProperty("active", "true" if current_p == 4 else "false")
        self._vex_act_btn.style().unpolish(self._vex_act_btn)
        self._vex_act_btn.style().polish(self._vex_act_btn)

    def apply_layout_preset(self, preset: str) -> None:
        if preset == "cozy":
            self.enter_room(play_stand_up=True)
            return
        self.enter_atx_os(play_sound=False)
        if preset == "learn":
            self.switch_page(1)
        elif preset == "hack":
            self.switch_page(2)
        elif preset == "defend":
            self.switch_page(13)
        self.toast.show_message(f"Пресет раскладки: {preset.upper()}", "info", 1800)

    def toggle_zen_mode(self) -> None:
        self._zen_mode = not self._zen_mode
        self.activity_bar.setVisible(not self._zen_mode)
        self.subnav_bar.setVisible(not self._zen_mode)
        self.statusBar().setVisible(not self._zen_mode)
        if self._zen_mode:
            self.toast.show_message("Zen Mode включён (F11 для выхода)", "info", 2000)

    def _insert_guide_cmd(self, cmd: str) -> None:
        self.desktop.open_app("terminal")
        self.terminal_widget.cmd_input.setText(cmd)
        self.terminal_widget.cmd_input.setFocus()

    def switch_page(self, index: int) -> None:
        app_id = getattr(self, "_page_to_app_id", {}).get(index)
        if app_id and hasattr(self, "desktop"):
            self.desktop.open_app(app_id)
            return
        self.stack.setCurrentIndex(index)
        if index in self._page_to_group:
            self._active_group_idx = self._page_to_group[index]
        self._rebuild_subnav()

    def _dismiss_title_continue(self) -> None:
        self.sound.play("boot")
        self.title_overlay.setVisible(False)

    def _dismiss_title_new_career(self) -> None:
        self.title_overlay.setVisible(False)
        self.open_character_editor()

    def _dismiss_title_quick_lab(self) -> None:
        self.sound.play("blip")
        self.title_overlay.setVisible(False)
        self.enter_atx_os(play_sound=False)
        self.switch_page(5)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if hasattr(self, "title_overlay") and self.title_overlay.isVisible():
            self.title_overlay.setGeometry(self.rect())

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if hasattr(self, "room_view"):
            if self.isMinimized():
                self.room_view.pause()
            elif self._in_room:
                self.room_view.resume()

    def _refresh_profile_bar(self) -> None:
        profile = self.db.get_profile()
        xp = int(profile.get("xp", 0))
        rank_title, cur_min, next_min = get_rank_for_xp(xp)
        self.rank_lbl.setText(f"{rank_title} · {xp} XP")
        if hasattr(self, "desktop"):
            cr_now = int(self.db.get_room_state().get("credits", 0))
            tr_now = min(100, sum(int(e["noise_score"]) for e in self.db.get_opsec_events(30)))
            self.desktop.update_tray(xp, cr_now, tr_now)
        if rank_title != self._last_rank_title and xp > 0:
            self._last_rank_title = rank_title
            if hasattr(self, "rank_banner"):
                self.rank_banner.show_banner("★ RANK UP", rank_title, f"Достигнуто {xp} XP · открыты новые возможности!")
            self.sound.play("level_up")
        if next_min > cur_min:
            self.xp_bar.setMaximum(next_min - cur_min)
            animate_progress_bar(self.xp_bar, xp - cur_min, duration_ms=340 if self._gfx_mode != "low" else 0)
            pct = int(round(((xp - cur_min) / (next_min - cur_min)) * 100))
            self.xp_bar.setFormat(f"{pct}%")
        else:
            self.xp_bar.setMaximum(100)
            self.xp_bar.setValue(100)
            self.xp_bar.setFormat("MAX RANK")

        stats = self.db.get_stats()
        total_mods = len(self.loader.get_all_cards())
        self.stats_side.setText(
            f"Пройдено: {stats['completed']}/{total_mods}\n"
            f"Попыток: {stats['attempts']}\n"
            f"Ошибок разобрано: {stats['errors']}"
        )

    def _refresh_roadmap(self) -> None:
        progress = self.db.get_all_progress()
        active_id = self.active_mission.id if self.active_mission else self.db.get_profile().get("active_module_id", "")
        self.roadmap_view.render(self.loader.tiers, progress, active_id)

    def _on_difficulty_changed(self) -> None:
        mode = str(self.diff_combo.currentData())
        self._difficulty = mode
        self.db.set_difficulty(mode)
        self.defense_view.set_difficulty(mode)
        if self.active_mission:
            self.theory_view.set_mission(self.active_mission, self._difficulty)
            self._refresh_mentor_panel()
        self.statusBar().showMessage(f"Режим сложности изменён на: {DIFFICULTY_MODES[mode]['label']}")

    def select_module(self, module_id: str, switch_to_theory: bool = True) -> None:
        card = self.loader.get_card(module_id)
        if not card:
            return
        if not card.implemented:
            self.theory_view.set_placeholder_card(card)
            self.active_lbl.setText(f"M{card.number:02d}: {card.title} (шаблон)")
            if switch_to_theory:
                self.switch_page(1)
            return

        mission = self.loader.load_mission(module_id)
        if not mission:
            return
        self.active_mission = mission
        self.active_workspace = self.loader.prepare_workspace(mission)
        self.last_error = ""
        self.db.set_active_module(mission.id)

        self.active_lbl.setText(f"M{mission.number:02d}: {mission.title} ({mission.xp} XP)")
        self.theory_view.set_mission(mission, self._difficulty)
        if hasattr(self, "mission_guide"):
            self.mission_guide.set_mission(mission)
        self.terminal_widget.set_workspace(
            self.active_workspace,
            banner=f"=== M{mission.number:02d}: {mission.title} ===",
        )

        saved = self.db.load_code(mission.id, mission.target_file)
        if saved is None:
            target = self.active_workspace / mission.target_file
            saved = target.read_text(encoding="utf-8") if target.exists() else mission.starter_code
        self.code_editor.load_mission(mission, saved)

        self._refresh_mentor_panel()
        self._refresh_roadmap()
        self.statusBar().showMessage(f"Открыт модуль M{mission.number:02d}: {mission.title}")
        if switch_to_theory and hasattr(self, "desktop"):
            primary = "ide" if mission.kind == "code" else "terminal"
            self.desktop.open_mission_pair(primary)
        elif switch_to_theory:
            self.switch_page(1)

    def _toggle_ambient_mute(self, muted: bool) -> None:
        self.ambient.set_muted(muted)
        self.amb_mute.setText("🔇" if muted else "🔊")

    def _refresh_meta_views(self) -> None:
        self.toolkit_view.refresh(self.db.get_toolkit_scripts())
        self.diagnostics_view.refresh(self.db.get_weak_spots(3), self.db.get_review_queue())
        owned_raw = self.db.get_meta("owned_upgrades", "")
        owned = {x for x in owned_raw.split(",") if x}
        self.bounty_view.refresh(
            self.db.get_bounties(),
            int(self.db.get_room_state().get("credits", 0)),
            self.db.get_reputation(),
            owned,
        )
        self.narrative_view.refresh(self.db.get_npcs(), self.db.get_story_choices(), self.db.get_world_news(20))
        self.opsec_view.refresh(self.db.get_opsec_events(30))

    def _toggle_language(self) -> None:
        new_lang = "en" if i18n.lang == "ru" else "ru"
        self.db.set_setting("language", new_lang)
        i18n.set_language(new_lang)

    def _on_language_changed(self, lang: str) -> None:
        self._rebuild_subnav()
        self.toast.show_message(t("lang_switched"), "info", 2200)
        self.statusBar().showMessage(t("status_ready"))

    def open_command_palette(self) -> None:
        entries: list[tuple[str, str, str]] = [
            ("Switch Language: Русский (RU)", "lang", "ru"),
            ("Switch Language: English (EN)", "lang", "en"),
            ("Комната оператора (Room View)", "room", ""),
            ("Панель: 1. Roadmap (237 карточек)", "page", "0"),
            ("Панель: 2. Theory & Glossary", "page", "1"),
            ("Панель: 3. Lab / Terminal", "page", "2"),
            ("Панель: 4. Code IDE", "page", "3"),
            ("Панель: 5. Mentor (VEX)", "page", "4"),
            ("Панель: 6. Тренажёр (Endless Labs)", "page", "5"),
            ("Панель: 7. Arsenal (Tools & HTTP Repeater)", "page", "6"),
            ("Панель: 8. Evidence Board (DFIR)", "page", "7"),
            ("Панель: 9. My Toolkit", "page", "8"),
            ("Панель: 10. Weak Spots (Flash Drills)", "page", "9"),
            ("Панель: 11. Bounty Board (Контракты)", "page", "10"),
            ("Панель: 12. Mail & ATX-News", "page", "11"),
            ("Панель: 13. Live Defense (Red vs Blue)", "page", "12"),
            ("Панель: 14. Detection Lab (Sigma)", "page", "13"),
            ("Панель: 15. Threat Modeling (STRIDE)", "page", "14"),
            ("Панель: 16. OSINT & Phishing Lab", "page", "15"),
            ("Панель: 17. OPSEC Trace Log", "page", "16"),
            ("Панель: 18. Kill Chain & Blue Replay", "page", "17"),
            ("Настройки / Быстрый вход / Персонаж", "settings", ""),
        ]
        for c in self.loader.get_all_cards():
            tag = "✓" if c.implemented else "○"
            entries.append((f"{tag} #{c.number:03d} {c.title}", "module", c.id))
        dlg = CommandPaletteDialog(entries, parent=self)
        dlg.action_selected.connect(self._exec_palette_action)
        dlg.exec()

    def _exec_palette_action(self, atype: str, payload: str) -> None:
        if atype == "lang":
            self.db.set_setting("language", payload)
            i18n.set_language(payload)
        elif atype == "room":
            self.enter_room(play_stand_up=True)
        elif atype == "page":
            self.enter_atx_os(play_sound=False)
            self.switch_page(int(payload))
        elif atype == "settings":
            self.open_settings()
        elif atype == "module":
            self.enter_atx_os(play_sound=False)
            self.select_module(payload, switch_to_theory=True)

    def _on_story_choice(self, cid: str, ctitle: str, decision: str, npc_id: str, trust_delta: int, headline: str) -> None:
        if self.db.record_story_choice(cid, ctitle, decision, npc_id, trust_delta):
            self.db.add_world_news(headline, f"Решение оператора: {decision}", "STORY")
            self.db.add_xp(50)
            self.db.add_reputation(20)
            self.toast.show_message(f"★ Сюжетное решение принято! +50 XP, +20 Rep", "info")
            self._refresh_profile_bar()
            self._refresh_room()
            self._refresh_meta_views()

    def _on_defense_finished(self, won: bool, uptime: float, blocked: int, total: int) -> None:
        self.db.record_defense_run("Red vs Blue", self._difficulty, uptime, blocked, total, won)
        if won:
            self.db.add_xp(150)
            self.db.add_reputation(35)
            self.db.add_world_news("Атака на стенд успешно отражена!", f"Итоговый Uptime: {int(round(uptime))}% ({blocked}/{total} волн).", "DEFENSE")
            self.toast.show_message(f"✓ Защита пройдена! Uptime {int(round(uptime))}% · +150 XP", "success")
            self.sound.play("boot")
        else:
            self.toast.show_message("✗ Сервис упал (Uptime 0%). Попробуй ещё раз!", "error")
        self._refresh_profile_bar()
        self._refresh_room()
        self._refresh_meta_views()

    def _send_to_evidence_board(self, value: str) -> None:
        kind = "IP-адрес" if value.count(".") == 3 else "Фрагмент лога"
        self.evidence_view.add_evidence_card(kind, value, "Recon")
        self.evidence_view._emit_save()
        self.switch_page(7)
        self.statusBar().showMessage(f"📌 Добавлено в Evidence Board: {value}")

    def _on_incident_report_submitted(self, rep: dict) -> None:
        self.db.save_incident_report(
            rep["board_id"], rep["entry_point"], rep["affected_nodes"], rep["root_cause"],
            rep["iocs"], rep["patches"], rep["recommendations"], rep["grade"], rep["score"],
        )
        bonus = 120 if rep["grade"] == "A" else (70 if rep["grade"] == "B" else 30)
        self.db.add_xp(bonus)
        self.db.add_reputation(25 if rep["grade"] == "A" else 10)
        self.db.unlock_achievement("ach_dfir_report", "Первый Incident Report", f"Оценка: {rep['grade']}", "dfir")
        self._refresh_profile_bar()
        self._refresh_room()
        self._refresh_meta_views()
        self.statusBar().showMessage(f"✓ Incident Report сохранён (оценка {rep['grade']})! +{bonus} XP")

    def _save_to_toolkit(self, code: str) -> None:
        if not code.strip():
            return
        name, ok = QInputDialog.getText(self, "Сохранить в My Toolkit", "Название скрипта:", text=(self.active_mission.title[:28] if self.active_mission else "my_script"))
        if not ok or not name.strip():
            return
        ext = ".sh" if (self.active_mission and self.active_mission.language == "bash") else ".py"
        slug = "".join(c if c.isalnum() or c == "_" else "_" for c in name.lower()).strip("_") or "script"
        fname = f"{slug}{ext}"
        TOOLKIT_DIR.mkdir(parents=True, exist_ok=True)
        (TOOLKIT_DIR / fname).write_text(code, encoding="utf-8")
        ver = self.db.save_toolkit_script(slug, name.strip(), fname, f"Сохранено из {self.active_mission.id if self.active_mission else 'IDE'}", ext.lstrip("."), code)
        self._refresh_meta_views()
        self.statusBar().showMessage(f"💾 Сохранено в My Toolkit: {fname} (v{ver})")

    def _on_toolkit_executed(self, script_id: str) -> None:
        self.db.record_toolkit_use(script_id, minutes_saved=3)
        self._refresh_meta_views()

    def _launch_flash_drill(self, skill: str) -> None:
        cat = skill if skill in ("linux_logs", "python_coding", "sql_sqli", "networks_cidr", "crypto_encoding", "security_tools") else "linux_logs"
        self._generate_practice(cat)
        self.switch_page(5)
        self.statusBar().showMessage(f"⚡ Быстрая тренировка по теме: {skill}")

    def _start_bounty_contract(self, contract_id: str, category: str) -> None:
        self._active_bounty_id = contract_id
        self._generate_practice(category)
        self.switch_page(5)
        self.statusBar().showMessage("Контракт принят! Реши задачу в тренажёре для получения награды CR и репутации.")

    def _buy_upgrade(self, item_id: str, cost_cr: int) -> None:
        credits = int(self.db.get_room_state().get("credits", 0))
        if credits < cost_cr:
            return
        self.db.add_credits(-cost_cr)
        owned_raw = self.db.get_meta("owned_upgrades", "")
        owned = {x for x in owned_raw.split(",") if x}
        owned.add(item_id)
        self.db.set_meta("owned_upgrades", ",".join(sorted(owned)))
        self._refresh_room()
        self._refresh_meta_views()
        self.sound.play("boot")
        self.statusBar().showMessage(f"✓ Улучшение куплено: {item_id}")

    def _generate_new_bounty(self) -> None:
        import random
        cid, cli, tit, sto, cat, diff, cr, rep = random.choice(SAMPLE_CONTRACTS)
        new_id = f"{cid}_{random.randint(100,999)}"
        self.db.upsert_bounty({"contract_id": new_id, "client": cli, "title": tit, "story": sto, "category": cat, "difficulty": diff, "reward_cr": cr, "reward_rep": rep})
        self._refresh_meta_views()

    def _generate_practice(self, category: str) -> None:
        task = self.practice.generate(category, self._difficulty)
        self.practice_view.set_task(task)

    def _verify_practice(self, task: PracticeTask, user_input: str) -> None:
        verdict = self.practice.verify(task, user_input)
        self.db.record_practice(task.category, self._difficulty, verdict.passed, verdict.xp_awarded)
        self.practice_view.show_verdict(verdict.passed, verdict.message, verdict.xp_awarded)
        pstats = self.db.get_practice_summary()
        self.practice_view.update_stats(pstats["solved"], pstats["total"])
        if verdict.passed:
            # Gentle focus nudge after solving a random drill
            needs = self.db.get_needs()
            needs["focus"] = max(20.0, needs["focus"] - 2.0)
            self.db.save_needs(**needs)
            self.db.mark_skill_reviewed(task.category)
            if self._active_bounty_id:
                done_b = self.db.complete_bounty(self._active_bounty_id)
                self._active_bounty_id = None
                if done_b:
                    self.statusBar().showMessage(f"★ Контракт выполнен! +{done_b['reward_cr']} CR, +{done_b['reward_rep']} Rep")
            else:
                self.statusBar().showMessage(f"✓ Тренажёр: +{verdict.xp_awarded} XP, +{verdict.xp_awarded // 2} CR!")
            self.sound.play("coffee")
            self._refresh_profile_bar()
            self._refresh_room()
            self._refresh_meta_views()
        else:
            self.db.record_skill_error(task.category, verdict.message)
            self._refresh_meta_views()

    def _on_sigma_evaluated(self, rule_id: str, title: str, yaml_text: str, tp: int, fn: int, fp: int, passed: bool) -> None:
        self.db.save_sigma_rule(rule_id, title, yaml_text, tp, fn, fp, passed)
        if passed:
            self.db.add_xp(100)
            self.db.add_world_news("Новое правило Sigma прошло тесты", f"Правило «{title}»: TP={tp}, FN=0, FP=0.", "SIEM")
            self.toast.show_message("✓ Sigma-правило принято! +100 XP", "success")
            self._refresh_profile_bar()
            self._refresh_meta_views()

    def _on_stride_scored(self, node_id: str, threats: list[str], mit: str, score: int) -> None:
        self.db.save_stride_node(node_id, threats, mit, score)
        if score >= 80:
            self.db.add_xp(40)
            self.toast.show_message(f"✓ STRIDE {node_id}: {score}/100 (+40 XP)", "success")
            self._refresh_profile_bar()

    def _on_osint_evaluated(self, case_id: str, verdict: str, iocs: list[str], passed: bool) -> None:
        self.db.save_osint_case(case_id, verdict, iocs, passed)
        if passed:
            self.db.add_xp(80)
            self.toast.show_message("✓ Фишинговое письмо разобрано! +80 XP", "success")
            self._refresh_profile_bar()

    def _on_killchain_advanced(self, sid: str, stage_idx: int, mode: str, completed: bool) -> None:
        self.db.save_killchain_progress(sid, stage_idx, mode, completed)
        if completed:
            bonus = 180 if mode == "blue" else 100
            self.db.add_xp(bonus)
            self.toast.show_message(f"✓ Kill Chain ({mode.upper()}) завершён! +{bonus} XP", "success")
            self._refresh_profile_bar()

    def _on_tool_practiced(self, tool_id: str, cmd: str, ach_title: str) -> None:
        op = evaluate_command_opsec(cmd)
        self.db.record_opsec_event("Arsenal", cmd, op.noise, op.trace_note, op.quiet_tip)
        delta_xp, unlocked = self.db.record_tool_run(tool_id, cmd, bonus_xp=25, ach_title=ach_title)
        self.arsenal_view.set_progress(self.db.get_tools_progress())
        self.opsec_view.refresh(self.db.get_opsec_events(30))
        if unlocked:
            self.sound.play("boot")
            self._refresh_profile_bar()
            self._refresh_room()
            self.toast.show_message(f"★ Достижение: {ach_title}! +{delta_xp} XP", "success")

    def _autosave_code(self, code: str) -> None:
        if self.active_mission:
            self.db.save_code(self.active_mission.id, self.active_mission.target_file, code)
            self.sound.play("key")

    # --- Living Room, Needs & Settings ---
    def enter_room(self, play_stand_up: bool = True) -> None:
        self._in_room = True
        self._refresh_room()
        self.outer_stack.setCurrentIndex(0)
        self.room_view.resume()
        if play_stand_up:
            self.room_view.on_return_from_pc()
        self.statusBar().showMessage("Комната оператора. Нажми на стол чтобы вернуться в ATX-OS, или отдохни.")

    def enter_atx_os(self, play_sound: bool = True) -> None:
        if hasattr(self, "title_overlay") and self.title_overlay.isVisible():
            self.title_overlay.setVisible(False)
        self._in_room = False
        self.room_view.pause()
        self.outer_stack.setCurrentIndex(1)
        if play_sound:
            self.sound.play("boot")
        if hasattr(self, "desktop"):
            xp_now = int(self.db.get_profile().get("xp", 0))
            cr_now = int(self.db.get_room_state().get("credits", 0))
            tr_now = min(100, sum(int(e["noise_score"]) for e in self.db.get_opsec_events(30)))
            self.desktop.update_tray(xp_now, cr_now, tr_now)
            primary = "ide" if (self.active_mission and self.active_mission.kind == "code") else "terminal"
            self.desktop.open_mission_pair(primary)
        self._refresh_profile_bar()
        self.statusBar().showMessage("Режим работы ATX-OS. Нажми «← Комната (ESC)», чтобы встать из-за стола.")

    def _on_escape_pressed(self) -> None:
        if not self._in_room:
            self.enter_room(play_stand_up=True)

    def _refresh_room(self) -> None:
        char = self.db.get_character()
        room_state = self.db.get_room_state()
        needs = self.db.get_needs()
        profile = self.db.get_profile()
        stats = self.db.get_stats()
        unlocks = compute_room_unlocks(int(profile.get("xp", 0)), int(stats.get("completed", 0)), str(char.get("room_theme", "beginner")))
        stickers = [tid for tid, v in self.db.get_tools_progress().items() if v.get("completed")]
        self.room_view.refresh(char, room_state, needs, unlocks, stickers=stickers)
        self.needs_mini_lbl.setText(f"⚡{int(needs['energy'])}% · 🎯{int(needs['focus'])}%")

    def _handle_room_action(self, action: str) -> None:
        needs = self.db.get_needs()
        room_state = self.db.get_room_state()
        if action == "coffee":
            self.sound.play("coffee")
            needs["focus"] = min(100.0, needs["focus"] + 22.0)
            needs["caffeine"] = min(100.0, needs["caffeine"] + 26.0)
            needs["mood"] = min(100.0, needs["mood"] + 8.0)
            needs["energy"] = min(100.0, needs["energy"] + 8.0)
            self.db.save_needs(**needs)
            self.room_view.canvas.show_bubble("Кофе готов: +Фокус, +Кофеин!")
        elif action == "snack":
            self.sound.play("coffee")
            needs["energy"] = min(100.0, needs["energy"] + 20.0)
            needs["mood"] = min(100.0, needs["mood"] + 12.0)
            self.db.save_needs(**needs)
            self.room_view.canvas.show_bubble("Вкусный перекус: +Энергия, +Настроение!")
        elif action == "stretch":
            self.sound.play("rest")
            needs["focus"] = min(100.0, needs["focus"] + 14.0)
            needs["mood"] = min(100.0, needs["mood"] + 10.0)
            needs["energy"] = min(100.0, needs["energy"] + 6.0)
            needs["session_minutes"] = 0.0
            self.db.save_needs(**needs)
        elif action == "bed":
            self.sound.play("rest")
            needs["energy"] = 100.0
            needs["focus"] = max(needs["focus"], 88.0)
            needs["mood"] = min(100.0, needs["mood"] + 18.0)
            needs["caffeine"] = max(0.0, needs["caffeine"] - 35.0)
            needs["session_minutes"] = 0.0
            self.db.save_needs(**needs)
            new_tod = next_time_of_day(str(room_state.get("time_of_day", "evening")))
            self.db.save_room_state(time_of_day=new_tod)
            self.room_view.canvas.show_bubble(f"Выспался! На улице: {TIME_LABELS.get(new_tod, new_tod)}.")
        elif action == "cycle_time":
            new_tod = next_time_of_day(str(room_state.get("time_of_day", "evening")))
            self.db.save_room_state(time_of_day=new_tod)
        self._refresh_room()

    def _tick_needs(self) -> None:
        if self._in_room:
            return
        needs = self.db.get_needs()
        needs["energy"] = max(15.0, needs["energy"] - 0.8)
        needs["focus"] = max(20.0, needs["focus"] - 1.1)
        needs["caffeine"] = max(0.0, needs["caffeine"] - 1.4)
        needs["session_minutes"] += 0.5
        self.db.save_needs(**needs)
        self.needs_mini_lbl.setText(f"⚡{int(needs['energy'])}% · 🎯{int(needs['focus'])}%")
        if needs["focus"] < 40 or needs["energy"] < 35:
            self.statusBar().showMessage("Персонаж слегка устал — загляни в комнату (ESC) за глотком кофе или разминкой.")

    def open_character_editor(self) -> None:
        char = self.db.get_character()
        xp = int(self.db.get_profile().get("xp", 0))
        dlg = CharacterCreationDialog(char, xp=xp, is_first_launch=False, parent=self)
        if dlg.exec() == dlg.DialogCode.Accepted and dlg.result_data:
            d = dlg.result_data
            self.db.save_character(
                name=d["name"],
                handle=d["handle"],
                outfit=d["outfit"],
                hair=d["hair"],
                accessory=d["accessory"],
                accent_color=d["accent_color"],
                room_theme=d["room_theme"],
                quick_start=d["quick_start"],
                sound_enabled=d["sound_enabled"],
                mark_created=True,
            )
            self.sound.enabled = bool(d["sound_enabled"])
            self._refresh_room()
            self.statusBar().showMessage("Персонаж обновлён и сохранён.")

    def open_settings(self) -> None:
        char = self.db.get_character()
        room_state = self.db.get_room_state()
        cur_theme = self.db.get_meta("ui_theme", "atx_dark") or "atx_dark"
        dlg = SettingsDialog(char, room_state, rag_stats=self.rag.get_stats(), current_theme=cur_theme, current_gfx=self._gfx_mode, current_lang=i18n.lang, parent=self)
        dlg.edit_character_requested.connect(lambda: (dlg.reject(), self.open_character_editor()))
        dlg.reindex_rag_requested.connect(self._reindex_rag)
        if dlg.exec() == dlg.DialogCode.Accepted and dlg.result_prefs:
            p = dlg.result_prefs
            self.db.set_character_preferences(quick_start=p["quick_start"], sound_enabled=p["sound_enabled"])
            self.db.save_room_state(time_of_day=p["time_of_day"], weather=p["weather"])
            self.sound.enabled = bool(p["sound_enabled"])
            new_theme = p.get("ui_theme", "atx_dark")
            self.db.set_meta("ui_theme", new_theme)
            self._gfx_mode = p.get("gfx_mode", "full")
            self.db.set_meta("gfx_mode", self._gfx_mode)
            self.room_view.canvas.set_gfx_mode(self._gfx_mode)
            new_lang = p.get("language", "ru")
            self.db.set_setting("language", new_lang)
            i18n.set_language(new_lang)
            app = QApplication.instance()
            if app:
                app.setStyleSheet(build_stylesheet(new_theme))
            self._refresh_room()
            self.toast.show_message(f"GFX: {self._gfx_mode.upper()} · LANG: {new_lang.upper()}", "info", 2200)

    def _reset_starter_code(self) -> None:
        if not self.active_mission:
            return
        self.code_editor.set_code(self.active_mission.starter_code)
        self.db.save_code(self.active_mission.id, self.active_mission.target_file, self.active_mission.starter_code)
        self.statusBar().showMessage("Шаблон кода сброшен к исходному состоянию.")

    def _run_code(self, code: str) -> None:
        if not self.active_mission or not self.active_workspace:
            return
        self.db.save_code(self.active_mission.id, self.active_mission.target_file, code)
        rc, stdout, stderr = self.runner.run_code(self.active_mission, self.active_workspace, code)
        self.code_editor.show_run_output(rc, stdout, stderr)
        if rc != 0 or stderr:
            self.last_error = stderr or stdout
            err_type = self.mentor.extract_error_type(self.last_error)
            self.db.record_error(self.active_mission.id, err_type, self.last_error, self._difficulty)
            self.db.record_skill_error(err_type, self.last_error)
            self._refresh_meta_views()
            self.db.add_mentor_message(
                self.active_mission.id,
                "VEX",
                self.mentor.explain_error(self.last_error, self._difficulty),
            )
            self._refresh_mentor_panel()
            self._refresh_profile_bar()
            self.statusBar().showMessage(f"Ошибка ({err_type}). Открой вкладку Mentor (VEX) для разбора.")
        else:
            self.statusBar().showMessage("Код выполнен успешно (код выхода 0).")

    def _verify_from_terminal(self) -> None:
        code = self.code_editor.get_code() if self.active_mission else ""
        self._verify_code(code)
        self.switch_page(3)

    def _verify_code(self, code: str) -> None:
        if not self.active_mission or not self.active_workspace:
            return
        self.db.save_code(self.active_mission.id, self.active_mission.target_file, code)
        result = self.runner.verify(self.active_mission, self.active_workspace, code, self._difficulty)

        mult = float(DIFFICULTY_MODES.get(self._difficulty, DIFFICULTY_MODES["zero"])["xp_multiplier"])
        checks_data = [{"name": c.name, "passed": c.passed, "message": c.message} for c in result.checks]
        delta_xp = self.db.record_attempt(
            module_id=self.active_mission.id,
            mode=self._difficulty,
            passed=result.passed,
            score=result.score,
            max_score=result.max_score,
            base_xp=self.active_mission.xp,
            xp_multiplier=mult,
            checks_data=checks_data,
        )
        self.code_editor.show_verify_result(result, delta_xp)

        if result.passed:
            msg = f"Отличная работа! Миссия M{self.active_mission.number:02d} пройдена ({result.score}/{result.max_score}). Начислено +{delta_xp} XP."
            self.db.add_mentor_message(self.active_mission.id, "VEX", msg)
            self.sound.play("level_up")
            self.toast.show_message(f"✓ Миссия выполнена! +{delta_xp} XP", "success")
            self.statusBar().showMessage(f"✓ Миссия выполнена! +{delta_xp} XP")
        else:
            if self._gfx_mode != "low":
                shake_widget(self.code_editor.console)
            self.sound.play("error")
            self.last_error = result.raw_error or "\n".join(c.message for c in result.checks if not c.passed)
            err_type = self.mentor.extract_error_type(self.last_error)
            self.db.record_error(self.active_mission.id, err_type, self.last_error, self._difficulty)
            self.db.record_skill_error(err_type, self.last_error)
            self._refresh_meta_views()
            self.db.add_mentor_message(
                self.active_mission.id,
                "VEX",
                self.mentor.explain_error(self.last_error, self._difficulty),
            )
            self.statusBar().showMessage(f"✗ Тесты не пройдены ({result.score}/{result.max_score}). Проверь вкладку Mentor (VEX).")

        self._refresh_mentor_panel()
        self._refresh_profile_bar()
        self._refresh_roadmap()
        self._refresh_room()

    def _refresh_mentor_panel(self) -> None:
        if not self.active_mission:
            return
        prog = self.db.get_module_progress(self.active_mission.id)
        used = int(prog.get("hints_used", 0))
        max_hints = int(DIFFICULTY_MODES.get(self._difficulty, DIFFICULTY_MODES["zero"])["max_hints"])
        total = min(max_hints, len(self.active_mission.hints)) if max_hints > 0 else 0
        remaining = max(0, total - used)
        self.mentor_widget.set_hint_status(remaining, total, DIFFICULTY_MODES[self._difficulty]["short"])
        msgs = self.db.get_mentor_messages(self.active_mission.id)
        self.mentor_widget.set_messages(msgs)

    def _mentor_ask(self, text: str) -> None:
        if not self.active_mission:
            return
        self.db.add_mentor_message(self.active_mission.id, "USER", text)
        reply, hits = self.mentor.search_structured(
            text, self.active_mission, self._difficulty, self.last_error, self.mentor_widget.get_filter()
        )
        self.db.add_mentor_message(self.active_mission.id, "VEX", reply)
        self.mentor_widget.set_sources(hits)
        self._refresh_mentor_panel()

    def _mentor_remind_theory(self) -> None:
        if not self.active_mission:
            return
        self.switch_page(1)
        self.statusBar().showMessage(f"Открыта теория урока: {self.active_mission.title}")

    def _mentor_tools_cheatsheet(self) -> None:
        self.switch_page(6)
        self.statusBar().showMessage("Открыта шпаргалка инструментов Arsenal.")

    def _on_rag_source_clicked(self, source_type: str, source_id: str) -> None:
        if source_type == "lesson":
            self.select_module(source_id, switch_to_theory=True)
        elif source_type == "tool":
            self.switch_page(6)
        elif source_type == "toolkit":
            self.switch_page(8)
        elif source_type == "glossary":
            self.switch_page(1)
        else:
            self._mentor_explain_last_error()

    def _mentor_hint(self) -> None:
        if not self.active_mission:
            return
        prog = self.db.get_module_progress(self.active_mission.id)
        used = int(prog.get("hints_used", 0))
        allowed, msg, _ = self.mentor.get_hint(self.active_mission, self._difficulty, used)
        if allowed:
            self.db.record_hint_used(self.active_mission.id)
        self.db.add_mentor_message(self.active_mission.id, "VEX", msg)
        self._refresh_mentor_panel()

    def _mentor_explain_last_error(self) -> None:
        if not self.active_mission:
            return
        explanation = self.mentor.explain_error(self.last_error, self._difficulty)
        self.db.add_mentor_message(self.active_mission.id, "VEX", explanation)
        self._refresh_mentor_panel()

    def _reindex_rag(self) -> None:
        st = self.rag.reindex_all(self.loader)
        self.toast.show_message(f"✓ База знаний переиндексирована: {st['total']} чанков", "success")

    def closeEvent(self, event) -> None:
        self._needs_timer.stop()
        self.defense_view.stop_scenario()
        self.room_view.pause()
        self.ambient.stop()
        self.rag.close()
        self.db.close()
        super().closeEvent(event)
