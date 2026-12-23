"""VS Code-style Ctrl+K Command Palette for instant navigation across ATX-OS and all 237 modules."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE


class CommandPaletteDialog(QDialog):
    action_selected = Signal(str, str)  # action_type, payload

    def __init__(self, entries: list[tuple[str, str, str]], parent: QWidget | None = None) -> None:
        """entries: list of (display_label, action_type, payload)."""
        super().__init__(parent)
        self.setWindowTitle("ATX-OS // Палитра команд (Ctrl+K)")
        self.setModal(True)
        self.resize(560, 380)
        self._entries = entries

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Введи команду, название окна или урока (например: nmap, Room, SQL, Arsenal)...")
        self.search.textChanged.connect(self._filter)
        self.search.returnPressed.connect(self._accept_current)
        root.addWidget(self.search)

        self.list_w = QListWidget()
        self.list_w.itemDoubleClicked.connect(lambda _it: self._accept_current())
        root.addWidget(self.list_w, 1)

        self._filter("")
        self.search.setFocus()

    def _filter(self, query: str) -> None:
        q = query.strip().lower()
        self.list_w.clear()
        shown = 0
        for label, atype, payload in self._entries:
            if not q or q in label.lower() or q in payload.lower():
                item = QListWidgetItem(label)
                item.setData(Qt.ItemDataRole.UserRole, (atype, payload))
                self.list_w.addItem(item)
                shown += 1
                if shown >= 60:
                    break
        if self.list_w.count() > 0:
            self.list_w.setCurrentRow(0)

    def _accept_current(self) -> None:
        item = self.list_w.currentItem()
        if not item:
            return
        atype, payload = item.data(Qt.ItemDataRole.UserRole)
        self.action_selected.emit(str(atype), str(payload))
        self.accept()
