"""Character Creation & Customization Dialog with live animated preview."""
from __future__ import annotations

import time

from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE
from app.core.life import ACCENT_COLORS, ACCESSORIES, HAIRSTYLES, OUTFITS, ROOM_THEMES
from app.ui.character_renderer import draw_character


class AvatarPreviewWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumSize(250, 290)
        self._character: dict = {}
        self._state = "idle"
        self._t0 = time.monotonic()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.start(45)

    def set_character(self, character: dict, state: str = "idle") -> None:
        self._character = dict(character)
        self._state = state
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()

        # Backdrop panel
        painter.fillRect(self.rect(), QColor("#070b11"))
        accent = QColor(self._character.get("accent_color", PALETTE["green"]))
        painter.setPen(QPen(accent.darker(180), 1))
        for x in range(0, w, 24):
            painter.drawLine(x, 0, x, h)
        for y in range(0, h, 24):
            painter.drawLine(0, y, w, y)

        # Platform glow
        painter.setPen(Qt.PenStyle.NoPen)
        glow = QColor(accent)
        glow.setAlpha(45)
        painter.setBrush(glow)
        painter.drawEllipse(w // 2 - 68, h - 56, 136, 26)

        t = time.monotonic() - self._t0
        draw_character(painter, w / 2, h - 40, 1.85, self._character, state=self._state, t=t, facing=1)

        # Handle badge
        handle = self._character.get("handle") or "operator"
        painter.setPen(accent)
        painter.drawText(0, 24, w, 22, Qt.AlignmentFlag.AlignCenter, f"@{handle}")

    def closeEvent(self, event) -> None:
        self._timer.stop()
        super().closeEvent(event)


class CharacterCreationDialog(QDialog):
    """Shown on first launch or from Settings to customize avatar & starting room."""

    def __init__(
        self,
        initial: dict,
        xp: int = 0,
        is_first_launch: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("ATX-OS // Создание персонажа" if is_first_launch else "ATX-OS // Редактор персонажа")
        self.setModal(True)
        self.resize(740, 470)
        self._xp = xp
        self._selected_color = str(initial.get("accent_color", "#00f59b"))
        self.result_data: dict = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        header = QLabel(
            "ДОБРО ПОЖАЛОВАТЬ В ZERO-DAY PROTOCOL // СОЗДАЙ СВОЕГО ОПЕРАТОРА"
            if is_first_launch
            else "НАСТРОЙКА ПЕРСОНАЖА И СТАРТОВОЙ КОМНАТЫ"
        )
        header.setObjectName("sectionTitle")
        root.addWidget(header)

        body = QHBoxLayout()
        body.setSpacing(16)

        # Left: live preview
        preview_box = QFrame()
        preview_box.setObjectName("panel")
        pb_l = QVBoxLayout(preview_box)
        pb_l.setContentsMargins(10, 10, 10, 10)
        self.preview = AvatarPreviewWidget()
        pb_l.addWidget(self.preview)

        anim_row = QHBoxLayout()
        for label, st in (("Idle", "idle"), ("Идёт", "walking"), ("Печать", "typing"), ("Кофе", "drinking_coffee")):
            b = QPushButton(label)
            b.setStyleSheet("padding: 3px 6px; font-size: 11px;")
            b.clicked.connect(lambda _=False, s=st: self._set_preview_state(s))
            anim_row.addWidget(b)
        pb_l.addLayout(anim_row)
        body.addWidget(preview_box)

        # Right: form
        form_box = QFrame()
        form_box.setObjectName("panel")
        fb_l = QVBoxLayout(form_box)
        fb_l.setContentsMargins(14, 14, 14, 14)

        form = QFormLayout()
        form.setSpacing(10)

        self.name_edit = QLineEdit(str(initial.get("name", "Алекс")))
        self.handle_edit = QLineEdit(str(initial.get("handle", "operator")))
        self.handle_edit.setPlaceholderText("например: ghost_dev")
        form.addRow("Имя:", self.name_edit)
        form.addRow("Никнейм (handle):", self.handle_edit)

        self.outfit_combo = QComboBox()
        for key, label in OUTFITS:
            self.outfit_combo.addItem(label, key)
        self._select_combo(self.outfit_combo, str(initial.get("outfit", "hoodie")))
        form.addRow("Стиль одежды:", self.outfit_combo)

        self.hair_combo = QComboBox()
        for key, label in HAIRSTYLES:
            self.hair_combo.addItem(label, key)
        self._select_combo(self.hair_combo, str(initial.get("hair", "short")))
        form.addRow("Причёска:", self.hair_combo)

        self.acc_combo = QComboBox()
        for key, label in ACCESSORIES:
            self.acc_combo.addItem(label, key)
        self._select_combo(self.acc_combo, str(initial.get("accessory", "headphones")))
        form.addRow("Аксессуар:", self.acc_combo)

        color_row = QHBoxLayout()
        self._color_btns: list[QPushButton] = []
        for hex_col, cname in ACCENT_COLORS:
            btn = QPushButton("")
            btn.setToolTip(cname)
            btn.setFixedSize(28, 28)
            btn.clicked.connect(lambda _=False, c=hex_col: self._pick_color(c))
            color_row.addWidget(btn)
            self._color_btns.append((btn, hex_col))
        color_row.addStretch()
        form.addRow("Цветовой акцент:", color_row)

        self.room_combo = QComboBox()
        for key, label, req_xp, desc in ROOM_THEMES:
            unlocked = xp >= req_xp
            suffix = f" ({desc})" if unlocked else f" [нужно {req_xp} XP]"
            self.room_combo.addItem(f"{label}{suffix}", (key, unlocked))
            if not unlocked:
                idx = self.room_combo.count() - 1
                self.room_combo.model().item(idx).setEnabled(False)
        for i in range(self.room_combo.count()):
            if self.room_combo.itemData(i)[0] == initial.get("room_theme", "beginner"):
                self.room_combo.setCurrentIndex(i)
                break
        form.addRow("Стартовая комната:", self.room_combo)

        fb_l.addLayout(form)
        fb_l.addStretch()

        self.quick_cb = QCheckBox("Быстрый вход (при запуске сразу открывать терминал/IDE)")
        self.quick_cb.setChecked(bool(initial.get("quick_start", 0)))
        self.sound_cb = QCheckBox("Мягкие звуковые эффекты (клики клавиш, кофе, запуск ПК)")
        self.sound_cb.setChecked(bool(initial.get("sound_enabled", 1)))
        fb_l.addWidget(self.quick_cb)
        fb_l.addWidget(self.sound_cb)

        body.addWidget(form_box, 1)
        root.addLayout(body, 1)

        # Actions
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        if not is_first_launch:
            cancel_btn = QPushButton("Отмена")
            cancel_btn.clicked.connect(self.reject)
            btn_row.addWidget(cancel_btn)
        start_btn = QPushButton("▸ ВОЙТИ В КОМНАТУ" if is_first_launch else "✓ СОХРАНИТЬ")
        start_btn.setObjectName("runBtn")
        start_btn.setMinimumHeight(36)
        start_btn.clicked.connect(self._save_and_accept)
        btn_row.addWidget(start_btn)
        root.addLayout(btn_row)

        # Signals for live preview
        self._preview_state = "idle"
        for w in (self.outfit_combo, self.hair_combo, self.acc_combo):
            w.currentIndexChanged.connect(self._update_preview)
        self.handle_edit.textChanged.connect(self._update_preview)
        self._refresh_color_buttons()
        self._update_preview()

    def _select_combo(self, combo: QComboBox, value: str) -> None:
        idx = combo.findData(value)
        if idx >= 0:
            combo.setCurrentIndex(idx)

    def _pick_color(self, hex_col: str) -> None:
        self._selected_color = hex_col
        self._refresh_color_buttons()
        self._update_preview()

    def _refresh_color_buttons(self) -> None:
        for btn, hex_col in self._color_btns:
            border = "#ffffff" if hex_col == self._selected_color else "#1f2a38"
            width = "2px" if hex_col == self._selected_color else "1px"
            btn.setStyleSheet(
                f"background-color: {hex_col}; border: {width} solid {border}; border-radius: 14px;"
            )

    def _set_preview_state(self, st: str) -> None:
        self._preview_state = st
        self._update_preview()

    def _current_dict(self) -> dict:
        room_data = self.room_combo.currentData()
        room_key = room_data[0] if isinstance(room_data, tuple) else "beginner"
        return {
            "name": self.name_edit.text().strip() or "Алекс",
            "handle": self.handle_edit.text().strip() or "operator",
            "outfit": str(self.outfit_combo.currentData()),
            "hair": str(self.hair_combo.currentData()),
            "accessory": str(self.acc_combo.currentData()),
            "accent_color": self._selected_color,
            "room_theme": room_key,
            "quick_start": self.quick_cb.isChecked(),
            "sound_enabled": self.sound_cb.isChecked(),
        }

    def _update_preview(self) -> None:
        self.preview.set_character(self._current_dict(), self._preview_state)

    def _save_and_accept(self) -> None:
        self.result_data = self._current_dict()
        self.accept()
