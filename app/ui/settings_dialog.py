"""Settings dialog: quick-start toggle, sound, time-of-day, weather, and edit character."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.core.life import TIME_LABELS, TIME_ORDER
from app.theme import THEME_ORDER, THEMES


class SettingsDialog(QDialog):
    edit_character_requested = Signal()
    reindex_rag_requested = Signal()

    def __init__(self, character: dict, room_state: dict, rag_stats: dict | None = None, current_theme: str = "atx_dark", current_gfx: str = "full", current_lang: str = "ru", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("ATX-OS // Настройки / Settings")
        self.setModal(True)
        self.resize(470, 500)
        self.result_prefs: dict = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        title = QLabel("НАСТРОЙКИ СРЕДЫ И АТМОСФЕРЫ")
        title.setObjectName("sectionTitle")
        root.addWidget(title)

        self.quick_cb = QCheckBox("Быстрый вход (сразу в терминал, без кат-сцены комнаты)")
        self.quick_cb.setChecked(bool(character.get("quick_start", 0)))
        self.sound_cb = QCheckBox("Мягкие звуковые эффекты (клавиатура, кофе, ПК)")
        self.sound_cb.setChecked(bool(character.get("sound_enabled", 1)))
        root.addWidget(self.quick_cb)
        root.addWidget(self.sound_cb)

        form = QFormLayout()
        self.time_combo = QComboBox()
        for k in TIME_ORDER:
            self.time_combo.addItem(TIME_LABELS[k], k)
        idx = self.time_combo.findData(room_state.get("time_of_day", "evening"))
        if idx >= 0:
            self.time_combo.setCurrentIndex(idx)
        form.addRow("Время суток за окном:", self.time_combo)

        self.weather_combo = QComboBox()
        self.weather_combo.addItem("Дождь (атмосферный)", "rain")
        self.weather_combo.addItem("Ясно", "clear")
        widx = self.weather_combo.findData(room_state.get("weather", "rain"))
        if widx >= 0:
            self.weather_combo.setCurrentIndex(widx)
        form.addRow("Погода за окном:", self.weather_combo)

        self.theme_combo = QComboBox()
        for tk in THEME_ORDER:
            self.theme_combo.addItem(THEMES[tk]["label"], tk)
        tidx = self.theme_combo.findData(current_theme)
        if tidx >= 0:
            self.theme_combo.setCurrentIndex(tidx)
        form.addRow("Тема оформления:", self.theme_combo)

        self.gfx_combo = QComboBox()
        self.gfx_combo.addItem("Full (60 FPS + параллакс + свечение + дождь)", "full")
        self.gfx_combo.addItem("Balanced (30 FPS, сбалансированный)", "balanced")
        self.gfx_combo.addItem("Low (минимум анимаций для слабых ПК)", "low")
        gidx = self.gfx_combo.findData(current_gfx)
        if gidx >= 0:
            self.gfx_combo.setCurrentIndex(gidx)
        form.addRow("Графика и эффекты:", self.gfx_combo)

        self.lang_combo = QComboBox()
        self.lang_combo.addItem("Русский (RU)", "ru")
        self.lang_combo.addItem("English (EN)", "en")
        lidx = self.lang_combo.findData(current_lang)
        if lidx >= 0:
            self.lang_combo.setCurrentIndex(lidx)
        form.addRow("Язык / Language:", self.lang_combo)
        root.addLayout(form)

        char_btn = QPushButton("✎ Редактировать персонажа / аватар")
        char_btn.clicked.connect(self._open_char_editor)
        root.addWidget(char_btn)

        # Local RAG Knowledge Base info (zero LLM / zero .gguf)
        rs = rag_stats or {}
        rag_lbl = QLabel(
            f"<b>База знаний (Local RAG · SQLite FTS5)</b><br>"
            f"Чанков: {rs.get('total', 0)} · Уроков: {rs.get('lessons', 0)} · "
            f"Терминов: {rs.get('glossary', 0)} · Инструментов: {rs.get('tools', 0)} · "
            f"Ошибок: {rs.get('errors', 0)} · Синонимов: {rs.get('aliases', 0)}"
        )
        rag_lbl.setWordWrap(True)
        rag_lbl.setObjectName("muted")
        root.addWidget(rag_lbl)
        reindex_btn = QPushButton("↻ Переиндексировать базу знаний")
        reindex_btn.clicked.connect(self.reindex_rag_requested.emit)
        root.addWidget(reindex_btn)
        root.addStretch()

        btns = QHBoxLayout()
        btns.addStretch()
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("✓ ПРИМЕНИТЬ")
        save_btn.setObjectName("runBtn")
        save_btn.clicked.connect(self._accept)
        btns.addWidget(cancel_btn)
        btns.addWidget(save_btn)
        root.addLayout(btns)

    def _open_char_editor(self) -> None:
        self.edit_character_requested.emit()

    def _accept(self) -> None:
        self.result_prefs = {
            "quick_start": self.quick_cb.isChecked(),
            "sound_enabled": self.sound_cb.isChecked(),
            "time_of_day": str(self.time_combo.currentData()),
            "weather": str(self.weather_combo.currentData()),
            "ui_theme": str(self.theme_combo.currentData()),
            "gfx_mode": str(self.gfx_combo.currentData()),
            "language": str(self.lang_combo.currentData()),
        }
        self.accept()
