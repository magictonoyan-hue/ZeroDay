"""Scalable 12-track Roadmap view with collapsible groups, progress bars, filters and search."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE
from app.core.models import ModuleCard, TierInfo


class RoadmapView(QWidget):
    module_selected = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tiers: list[TierInfo] = []
        self._progress: dict[str, dict] = {}
        self._active_id: str = ""
        # Track 1 expanded by default; tracks 2..12 collapsed for snappy rendering
        self._expanded_tracks: set[int] = {1}

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("ROADMAP // 12 ТЕМ · 225 УРОКОВ · 12 ЭКЗАМЕНОВ")
        title.setObjectName("sectionTitle")
        self.stats_lbl = QLabel("Загрузка программы...")
        self.stats_lbl.setObjectName("muted")
        title_box.addWidget(title)
        title_box.addWidget(self.stats_lbl)
        header.addLayout(title_box)
        header.addStretch()

        legend = QLabel(
            f"<span style='color:{PALETTE['green']}'>●</span> Пройден &nbsp;"
            f"<span style='color:{PALETTE['cyan']}'>●</span> В процессе &nbsp;"
            f"<span style='color:{PALETTE['text']}'>●</span> Доступен &nbsp;"
            f"<span style='color:{PALETTE['text_muted']}'>○</span> В разработке"
        )
        legend.setTextFormat(Qt.TextFormat.RichText)
        header.addWidget(legend)
        root.addLayout(header)

        # Search & Filter Toolbar
        bar = QFrame()
        bar.setObjectName("panel")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(10, 8, 10, 8)
        bl.setSpacing(8)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск по названию урока, теме или инструменту (например: grep, SQL, CIDR, Docker)...")
        self.search_edit.textChanged.connect(self._rerender)
        bl.addWidget(self.search_edit, 1)

        self.filter_combo = QComboBox()
        self.filter_combo.addItem("Фильтр: Все", "all")
        self.filter_combo.addItem("Доступные", "available")
        self.filter_combo.addItem("В процессе", "in_progress")
        self.filter_combo.addItem("Пройденные", "completed")
        self.filter_combo.addItem("Только экзамены", "exams")
        self.filter_combo.currentIndexChanged.connect(self._rerender)
        bl.addWidget(self.filter_combo)

        expand_btn = QPushButton("Развернуть все")
        expand_btn.clicked.connect(self._expand_all)
        collapse_btn = QPushButton("Свернуть все")
        collapse_btn.clicked.connect(self._collapse_all)
        bl.addWidget(expand_btn)
        bl.addWidget(collapse_btn)
        root.addWidget(bar)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setContentsMargins(0, 0, 8, 12)
        self.container_layout.setSpacing(10)
        self.scroll.setWidget(self.container)
        root.addWidget(self.scroll, 1)

    def render(self, tiers: list[TierInfo], progress: dict[str, dict], active_module_id: str) -> None:
        self._tiers = tiers
        self._progress = progress
        self._active_id = active_module_id
        self._rerender()

    def _expand_all(self) -> None:
        for t in self._tiers:
            for s in t.stages:
                self._expanded_tracks.add(s.id)
        self._rerender()

    def _collapse_all(self) -> None:
        self._expanded_tracks.clear()
        self._rerender()

    def _toggle_track(self, stage_id: int) -> None:
        if stage_id in self._expanded_tracks:
            self._expanded_tracks.remove(stage_id)
        else:
            self._expanded_tracks.add(stage_id)
        self._rerender()

    def _matches_filter(self, mod: ModuleCard, status: str, query: str, mode: str) -> bool:
        if mode == "available" and not mod.implemented:
            return False
        if mode == "in_progress" and status != "in_progress":
            return False
        if mode == "completed" and status != "completed":
            return False
        if mode == "exams" and mod.kind != "exam":
            return False
        if query:
            hay = f"{mod.title} {mod.summary} {mod.language} {mod.id}".lower()
            if query not in hay:
                return False
        return True

    def _rerender(self) -> None:
        while self.container_layout.count():
            item = self.container_layout.takeAt(0)
            w = item.widget()
            if w:
                w.setParent(None)
                w.deleteLater()

        query = self.search_edit.text().strip().lower()
        mode = str(self.filter_combo.currentData() or "all")
        auto_expand = bool(query or mode != "all")

        total_cards = 0
        total_completed = 0
        total_implemented = 0
        total_exams = 0

        for tier in self._tiers:
            t_color = [PALETTE["green"], PALETTE["cyan"], PALETTE["amber"], PALETTE["purple"]][tier.id % 4]
            tier_lbl = QLabel(f"СТУПЕНЬ {tier.id} // {tier.title} — {tier.subtitle}")
            tier_lbl.setStyleSheet(f"color: {t_color}; font-size: 13px; font-weight: bold; margin-top: 6px;")
            self.container_layout.addWidget(tier_lbl)

            for stage in tier.stages:
                st_total = len(stage.modules)
                st_done = sum(1 for m in stage.modules if self._progress.get(m.id, {}).get("status") == "completed")
                st_impl = sum(1 for m in stage.modules if m.implemented)
                total_cards += st_total
                total_completed += st_done
                total_implemented += st_impl
                total_exams += sum(1 for m in stage.modules if m.kind == "exam")

                filtered = [
                    m for m in stage.modules
                    if self._matches_filter(m, self._progress.get(m.id, {}).get("status", "unlocked"), query, mode)
                ]
                if auto_expand and not filtered:
                    continue

                is_open = auto_expand or (stage.id in self._expanded_tracks)
                frame = QFrame()
                frame.setObjectName("panel")
                fl = QVBoxLayout(frame)
                fl.setContentsMargins(12, 8, 12, 10)
                fl.setSpacing(8)

                hdr = QHBoxLayout()
                arrow = "▾" if is_open else "▸"
                toggle = QPushButton(f"{arrow}  Тема {stage.id}: {stage.title}")
                toggle.setStyleSheet(
                    f"text-align: left; border: none; background: transparent; "
                    f"font-size: 14px; font-weight: bold; color: {PALETTE['text']}; padding: 2px 4px;"
                )
                toggle.clicked.connect(lambda _=False, sid=stage.id: self._toggle_track(sid))
                hdr.addWidget(toggle, 1)

                impl_lbl = QLabel(f"Доступно: {st_impl}/{st_total}  ·  Пройдено: {st_done}/{st_total}")
                impl_lbl.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 11px;")
                hdr.addWidget(impl_lbl)

                pb = QProgressBar()
                pb.setFixedWidth(130)
                pb.setFixedHeight(14)
                pb.setMaximum(max(1, st_total))
                pb.setValue(st_done)
                pb.setFormat(f"{st_done}/{st_total}")
                hdr.addWidget(pb)
                fl.addLayout(hdr)

                sub = QLabel(stage.subtitle)
                sub.setObjectName("muted")
                fl.addWidget(sub)

                if is_open:
                    grid = QGridLayout()
                    grid.setSpacing(8)
                    for idx, mod in enumerate(filtered):
                        status = self._progress.get(mod.id, {}).get("status", "unlocked")
                        grid.addWidget(self._build_module_card(mod, status, mod.id == self._active_id), idx // 3, idx % 3)
                    fl.addLayout(grid)

                self.container_layout.addWidget(frame)

        self.container_layout.addStretch()
        self.stats_lbl.setText(
            f"Всего карточек: {total_cards} ({total_cards - total_exams} уроков + {total_exams} экзаменов) · "
            f"Доступно сейчас: {total_implemented} · Пройдено: {total_completed}"
        )

    def _build_module_card(self, mod: ModuleCard, status: str, is_active: bool) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        if is_active or status == "completed":
            border = PALETTE["green"]
        elif status == "in_progress":
            border = PALETTE["cyan"]
        elif mod.implemented:
            border = PALETTE["border_bright"]
        else:
            border = PALETTE["border"]

        card.setStyleSheet(
            f"QFrame#card {{ background-color: {PALETTE['panel_alt']}; "
            f"border: 1px solid {border}; border-radius: 6px; }}"
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 7, 10, 7)
        layout.setSpacing(4)

        top = QHBoxLayout()
        num_lbl = QLabel(f"#{mod.number:03d}")
        badge_color = PALETTE["purple"] if mod.kind == "exam" else PALETTE["cyan"]
        num_lbl.setStyleSheet(f"color: {badge_color}; font-weight: bold; font-size: 11px;")
        kind_lbl = QLabel(f"{mod.kind.upper()} · {mod.language.upper()} · {mod.xp} XP")
        kind_lbl.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 10px;")
        top.addWidget(num_lbl)
        top.addStretch()
        top.addWidget(kind_lbl)
        layout.addLayout(top)

        title = QLabel(mod.title)
        title.setWordWrap(True)
        title.setStyleSheet("font-weight: bold; font-size: 12px;")
        layout.addWidget(title)

        summary = QLabel(mod.summary)
        summary.setWordWrap(True)
        summary.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 11px;")
        layout.addWidget(summary)
        layout.addStretch()

        bottom = QHBoxLayout()
        if status == "completed":
            st_lbl = QLabel("● ПРОЙДЕН")
            st_lbl.setStyleSheet(f"color: {PALETTE['green']}; font-size: 10px; font-weight: bold;")
        elif status == "in_progress":
            st_lbl = QLabel("● В ПРОЦЕССЕ")
            st_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 10px; font-weight: bold;")
        elif mod.implemented:
            st_lbl = QLabel("● ДОСТУПЕН")
            st_lbl.setStyleSheet(f"color: {PALETTE['text']}; font-size: 10px;")
        else:
            st_lbl = QLabel("○ В РАЗРАБОТКЕ")
            st_lbl.setStyleSheet(f"color: {PALETTE['text_muted']}; font-size: 10px;")
        bottom.addWidget(st_lbl)
        bottom.addStretch()

        btn = QPushButton("АКТИВЕН" if is_active else ("ОТКРЫТЬ" if mod.implemented else "ИНФО"))
        btn.setFixedHeight(24)
        btn.setStyleSheet("padding: 1px 9px; font-size: 10px;")
        if is_active:
            btn.setStyleSheet(f"padding: 1px 9px; font-size: 10px; border-color: {PALETTE['green']}; color: {PALETTE['green']};")
        btn.clicked.connect(lambda _=False, mid=mod.id: self.module_selected.emit(mid))
        bottom.addWidget(btn)
        layout.addLayout(bottom)
        return card
