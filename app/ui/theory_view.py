"""Theory & Glossary view with adaptive difficulty text, ASCII diagram and checklist."""
from __future__ import annotations

import html
import re

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from app.config import DIFFICULTY_MODES, PALETTE
from app.core.models import Mission, ModuleCard


class TheoryView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._glossary_map: dict[str, str] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        self.title_lbl = QLabel("THEORY & GLOSSARY")
        self.title_lbl.setObjectName("sectionTitle")
        self.mode_badge = QLabel("")
        self.mode_badge.setStyleSheet(f"color: {PALETTE['green']}; font-weight: bold;")
        header.addWidget(self.title_lbl)
        header.addStretch()
        header.addWidget(self.mode_badge)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: theory + diagram
        left = QFrame()
        left.setObjectName("panel")
        left_l = QVBoxLayout(left)
        left_l.setContentsMargins(10, 10, 10, 10)
        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        left_l.addWidget(self.browser)
        splitter.addWidget(left)

        # Right: checklist + clickable glossary
        right = QFrame()
        right.setObjectName("panel")
        right_l = QVBoxLayout(right)
        right_l.setContentsMargins(10, 10, 10, 10)
        right_l.setSpacing(8)

        cl_title = QLabel("ЧЕК-ЛИСТ ЗАДАНИЯ")
        cl_title.setStyleSheet(f"color: {PALETTE['green']}; font-weight: bold;")
        right_l.addWidget(cl_title)

        self.checklist_box = QVBoxLayout()
        self.checklist_box.setSpacing(4)
        right_l.addLayout(self.checklist_box)

        gl_title = QLabel("СЛОВАРЬ ТЕРМИНОВ (кликни)")
        gl_title.setStyleSheet(f"color: {PALETTE['amber']}; font-weight: bold; margin-top: 8px;")
        right_l.addWidget(gl_title)

        self.glossary_list = QListWidget()
        self.glossary_list.currentItemChanged.connect(self._on_term_selected)
        right_l.addWidget(self.glossary_list, 1)

        self.term_def = QTextBrowser()
        self.term_def.setMaximumHeight(120)
        self.term_def.setPlaceholderText("Выбери термин выше, чтобы увидеть простое объяснение.")
        right_l.addWidget(self.term_def)

        splitter.addWidget(right)
        splitter.setSizes([760, 340])
        root.addWidget(splitter, 1)

    def _clear_checklist(self) -> None:
        while self.checklist_box.count():
            item = self.checklist_box.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def set_mission(self, mission: Mission, difficulty: str) -> None:
        mode_info = DIFFICULTY_MODES.get(difficulty, DIFFICULTY_MODES["zero"])
        self.title_lbl.setText(f"M{mission.number:02d} // {mission.title}")
        self.mode_badge.setText(f"Режим: {mode_info['label']}")
        self.mode_badge.setStyleSheet(f"color: {mode_info['color']}; font-weight: bold;")

        def _md_to_html(text: str) -> str:
            esc = html.escape(text)
            esc = re.sub(
                r"\*\*([^*]+)\*\*",
                r"<b style='color:#e6edf3;'>\1</b>",
                esc,
            )
            esc = re.sub(
                r"`([^`]+)`",
                f"<code style='background:#131b26;border:1px solid {PALETTE['border_bright']};"
                f"color:{PALETTE['green']};padding:1px 4px;border-radius:3px;'>\\1</code>",
                esc,
            )
            return esc.replace("\n", "<br>")

        theory_text = _md_to_html(mission.theory_for_mode(difficulty))
        goal_text = _md_to_html(mission.goal_for_mode(difficulty))
        blocks = mission.blocks or {}
        simple_html = _md_to_html(blocks.get("simple") or mission.theory_for_mode(difficulty))
        real_life_html = _md_to_html(blocks.get("real_life", ""))
        examples_html = _md_to_html(blocks.get("examples", ""))

        diagram_html = ""
        if mission.diagram_ascii.strip():
            diagram_html = (
                f"<pre style='background:#05080c;border:1px solid {PALETTE['border']};"
                f"padding:10px;color:{PALETTE['green']};font-size:12px;'>"
                f"{html.escape(mission.diagram_ascii)}</pre>"
            )

        block_sections = f"""
            <h3 style="color:{PALETTE['cyan']};margin-top:0;">1. ОБЪЯСНЕНИЕ ПРОСТЫМИ СЛОВАМИ</h3>
            <p>{simple_html}</p>
            <h3 style="color:{PALETTE['amber']};margin-top:14px;">2. ТЕРМИНОЛОГИЯ</h3>
            <p style="color:{PALETTE['text_muted']};font-size:12px;">Кликни на любой термин в правой панели «Словарь терминов» (данные синхронизированы с <code>content/glossary.json</code>).</p>
        """
        if real_life_html or diagram_html:
            block_sections += f"""
                <h3 style="color:{PALETTE['cyan']};margin-top:14px;">3. КАК ЭТО РАБОТАЕТ В РЕАЛЬНОЙ ЖИЗНИ</h3>
                <p>{real_life_html}</p>
                {diagram_html}
            """
        if examples_html:
            block_sections += f"""
                <h3 style="color:{PALETTE['amber']};margin-top:14px;">4. ПРИМЕРЫ ПРИМЕНЕНИЯ И ТИПИЧНАЯ ОШИБКА</h3>
                <div style='background:#05080c;border:1px solid {PALETTE['border']};padding:10px;color:{PALETTE['text']};font-size:12px;font-family:monospace;'>{examples_html}</div>
            """

        if not blocks:
            block_sections = f"<h3 style='color:{PALETTE['cyan']};margin-top:0;'>ТЕОРИЯ</h3><p>{theory_text}</p>{diagram_html}"

        body = f"""
        <div style="font-size:13px;line-height:1.55;color:{PALETTE['text']};">
            {block_sections}
            <h3 style="color:{PALETTE['green']};margin-top:16px;">ЗАДАЧА</h3>
            <p>{goal_text}</p>
        </div>
        """
        self.browser.setHtml(body)

        self._clear_checklist()
        if difficulty == "master":
            lbl = QLabel("В режиме Master чек-лист скрыт — опирайся на спецификацию задачи.")
            lbl.setWordWrap(True)
            lbl.setObjectName("muted")
            self.checklist_box.addWidget(lbl)
        else:
            for step in mission.checklist:
                clean_step = step.replace("**", "").replace("`", "")
                cb = QCheckBox(clean_step)
                self.checklist_box.addWidget(cb)

        self.glossary_list.clear()
        self._glossary_map = {}
        for entry in mission.glossary:
            term = entry.get("term", "")
            definition = entry.get("def", "")
            if term:
                self._glossary_map[term] = definition
                self.glossary_list.addItem(QListWidgetItem(term))
        if self.glossary_list.count() > 0:
            self.glossary_list.setCurrentRow(0)
        else:
            self.term_def.clear()

    def set_placeholder_card(self, card: ModuleCard) -> None:
        self.title_lbl.setText(f"M{card.number:02d} // {card.title} (Шаблон)")
        self.mode_badge.setText(f"Ступень {card.tier} · Этап {card.stage}")
        self.mode_badge.setStyleSheet(f"color: {PALETTE['amber']}; font-weight: bold;")
        docker_line = f"<p><b>Docker-образ (шаблон):</b> <code>{html.escape(card.docker_image)}</code></p>" if card.docker_image else ""
        self.browser.setHtml(
            f"""
            <div style="font-size:13px;line-height:1.55;">
                <h3 style="color:{PALETTE['amber']};margin-top:0;">МОДУЛЬ СТУПЕНИ {card.tier}</h3>
                <p>{html.escape(card.summary)}</p>
                <p><b>Тип:</b> {card.kind.upper()} &nbsp;·&nbsp; <b>Язык:</b> {card.language} &nbsp;·&nbsp; <b>Награда:</b> {card.xp} XP</p>
                {docker_line}
                <p style="color:{PALETTE['cyan']};">
                Этот модуль входит в полную программу (48 модулей), а для быстрого расширения лабораторий
                Ступеней 1–3 используй встроенный CLI-генератор:
                </p>
                <pre style="background:#05080c;border:1px solid {PALETTE['border']};padding:10px;color:{PALETTE['green']};">
python3 tools/gen_module.py --module {card.id} --title "{card.title}" --docker</pre>
            </div>
            """
        )
        self._clear_checklist()
        self.glossary_list.clear()
        self._glossary_map = {}
        self.term_def.clear()

    def _on_term_selected(self, current: QListWidgetItem | None, _prev: QListWidgetItem | None) -> None:
        if not current:
            return
        term = current.text()
        definition = self._glossary_map.get(term, "")
        self.term_def.setHtml(
            f"<b style='color:{PALETTE['cyan']}'>{html.escape(term)}</b><br>"
            f"<span style='color:{PALETTE['text']}'>{html.escape(definition)}</span>"
        )
