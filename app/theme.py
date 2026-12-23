"""Unified ATX-OS Design System supporting 3 polished switchable themes."""
from __future__ import annotations

THEMES: dict[str, dict[str, str]] = {
    "atx_dark": {
        "label": "ATX Dark (Emerald / Cyan)",
        "bg": "#070a0f",
        "panel": "#0d121a",
        "panel_alt": "#131b26",
        "hover": "#1b2636",
        "border": "#1f2d40",
        "border_bright": "#2d4059",
        "text": "#e6edf3",
        "text_muted": "#8b949e",
        "text_dim": "#546070",
        "green": "#00f59b",
        "cyan": "#00d2ff",
        "red": "#ff3366",
        "amber": "#ffb800",
        "purple": "#a855f7",
        "code_bg": "#05080c",
    },
    "amber_crt": {
        "label": "Amber CRT (Retro Terminal)",
        "bg": "#0b0905",
        "panel": "#130f08",
        "panel_alt": "#1b160c",
        "hover": "#261f11",
        "border": "#362b18",
        "border_bright": "#4d3c20",
        "text": "#f7e7c4",
        "text_muted": "#b09d78",
        "text_dim": "#73654a",
        "green": "#ffb800",
        "cyan": "#ffd166",
        "red": "#ff4d4d",
        "amber": "#ff9f1c",
        "purple": "#e09f3e",
        "code_bg": "#070502",
    },
    "midnight_slate": {
        "label": "Midnight Slate (Calm Reading)",
        "bg": "#0e131b",
        "panel": "#141b26",
        "panel_alt": "#1a2332",
        "hover": "#232f42",
        "border": "#283548",
        "border_bright": "#384963",
        "text": "#dce4ef",
        "text_muted": "#93a1b5",
        "text_dim": "#606f85",
        "green": "#5eead4",
        "cyan": "#7dd3fc",
        "red": "#fb7185",
        "amber": "#fcd34d",
        "purple": "#c4b5fd",
        "code_bg": "#0a0e15",
    },
}

THEME_ORDER = ["atx_dark", "amber_crt", "midnight_slate"]


def build_stylesheet(theme_key: str = "atx_dark") -> str:
    p = THEMES.get(theme_key, THEMES["atx_dark"])
    return f"""
    * {{
        font-family: "Inter", "Segoe UI", "Noto Sans", "DejaVu Sans", sans-serif;
        color: {p['text']};
        font-size: 13px;
    }}
    QMainWindow, QWidget {{
        background-color: {p['bg']};
    }}
    QLabel {{
        background-color: transparent;
        border: none;
    }}
    QPushButton#topbarIcon {{
        padding: 3px 4px;
        font-size: 14px;
    }}
    QFrame#panel {{
        background-color: {p['panel']};
        border: 1px solid {p['border']};
        border-radius: 6px;
    }}
    QFrame#card {{
        background-color: {p['panel_alt']};
        border: 1px solid {p['border']};
        border-radius: 6px;
    }}
    QFrame#card:hover {{
        background-color: {p['hover']};
        border-color: {p['border_bright']};
    }}
    QFrame#topbar {{
        background-color: {p['panel']};
        border-bottom: 1px solid {p['border']};
    }}
    QFrame#activityBar {{
        background-color: {p['panel']};
        border-right: 1px solid {p['border']};
    }}
    QFrame#subnavBar {{
        background-color: {p['bg']};
        border-bottom: 1px solid {p['border']};
    }}
    QLabel#brandTitle {{
        color: {p['green']};
        font-size: 14px;
        font-weight: bold;
        letter-spacing: 0.6px;
    }}
    QLabel#brandSub {{
        color: {p['text_muted']};
        font-size: 11px;
    }}
    QLabel#sectionTitle {{
        color: {p['cyan']};
        font-size: 15px;
        font-weight: bold;
    }}
    QLabel#muted {{
        color: {p['text_muted']};
        font-size: 12px;
    }}
    QPushButton {{
        background-color: {p['panel_alt']};
        border: 1px solid {p['border']};
        border-radius: 5px;
        padding: 5px 11px;
        color: {p['text']};
        font-size: 12px;
    }}
    QPushButton:hover {{
        background-color: {p['hover']};
        border-color: {p['border_bright']};
        color: {p['cyan']};
    }}
    QPushButton:pressed {{
        background-color: {p['border']};
    }}
    QPushButton#activityBtn {{
        background-color: transparent;
        border: none;
        border-left: 3px solid transparent;
        border-radius: 0px;
        font-size: 18px;
        padding: 10px 0px;
        color: {p['text_muted']};
    }}
    QPushButton#activityBtn:hover {{
        background-color: {p['hover']};
        color: {p['text']};
    }}
    QPushButton#activityBtn[active="true"] {{
        border-left: 3px solid {p['cyan']};
        color: {p['cyan']};
        background-color: {p['panel_alt']};
    }}
    QPushButton#subnavBtn {{
        background-color: transparent;
        border: 1px solid transparent;
        border-radius: 4px;
        padding: 4px 10px;
        color: {p['text_muted']};
        font-size: 12px;
    }}
    QPushButton#subnavBtn:hover {{
        background-color: {p['hover']};
        color: {p['text']};
    }}
    QPushButton#subnavBtn[active="true"] {{
        background-color: {p['panel_alt']};
        border-color: {p['border_bright']};
        color: {p['cyan']};
        font-weight: bold;
    }}
    QPushButton#presetBtn {{
        background-color: {p['bg']};
        border: 1px solid {p['border']};
        border-radius: 4px;
        padding: 3px 9px;
        color: {p['text_muted']};
        font-size: 11px;
    }}
    QPushButton#presetBtn:hover {{
        border-color: {p['cyan']};
        color: {p['text']};
    }}
    QPushButton#runBtn {{
        background-color: {p['panel_alt']};
        border: 1px solid {p['green']};
        color: {p['green']};
        font-weight: bold;
    }}
    QPushButton#runBtn:hover {{
        background-color: {p['green']};
        color: {p['bg']};
    }}
    QPushButton#verifyBtn {{
        background-color: {p['panel_alt']};
        border: 1px solid {p['cyan']};
        color: {p['cyan']};
        font-weight: bold;
    }}
    QPushButton#verifyBtn:hover {{
        background-color: {p['cyan']};
        color: {p['bg']};
    }}
    QPushButton#hintBtn {{
        background-color: {p['panel_alt']};
        border: 1px solid {p['amber']};
        color: {p['amber']};
        font-weight: bold;
    }}
    QPushButton#hintBtn:hover {{
        background-color: {p['amber']};
        color: {p['bg']};
    }}
    QPushButton#dangerBtn {{
        background-color: {p['panel_alt']};
        border: 1px solid {p['red']};
        color: {p['red']};
        font-weight: bold;
    }}
    QPushButton#dangerBtn:hover {{
        background-color: {p['red']};
        color: {p['bg']};
    }}
    QComboBox {{
        background-color: {p['panel_alt']};
        border: 1px solid {p['border']};
        border-radius: 5px;
        padding: 4px 10px;
        min-width: 140px;
        font-size: 12px;
    }}
    QComboBox:hover {{
        border-color: {p['border_bright']};
    }}
    QComboBox QAbstractItemView {{
        background-color: {p['panel']};
        border: 1px solid {p['border_bright']};
        selection-background-color: {p['hover']};
        selection-color: {p['cyan']};
    }}
    QPlainTextEdit, QTextEdit {{
        font-family: "JetBrains Mono", "Cascadia Code", "DejaVu Sans Mono", "Consolas", monospace;
        background-color: {p['code_bg']};
        border: 1px solid {p['border']};
        border-radius: 5px;
        padding: 6px;
        font-size: 12px;
        selection-background-color: {p['hover']};
    }}
    QTextBrowser {{
        background-color: {p['code_bg']};
        border: 1px solid {p['border']};
        border-radius: 5px;
        padding: 8px;
    }}
    QLineEdit {{
        background-color: {p['code_bg']};
        border: 1px solid {p['border']};
        border-radius: 5px;
        padding: 5px 10px;
        font-size: 12px;
    }}
    QLineEdit:focus {{
        border-color: {p['cyan']};
    }}
    QProgressBar {{
        background-color: {p['code_bg']};
        border: 1px solid {p['border']};
        border-radius: 4px;
        text-align: center;
        color: {p['text']};
        height: 12px;
        font-size: 10px;
    }}
    QProgressBar::chunk {{
        background-color: {p['green']};
        border-radius: 3px;
    }}
    QScrollArea {{
        border: none;
        background-color: transparent;
    }}
    QScrollBar:vertical, QScrollBar:horizontal {{
        background: transparent;
        width: 8px;
        height: 8px;
        margin: 0px;
    }}
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {{
        background: {p['border_bright']};
        border-radius: 4px;
        min-height: 24px;
        min-width: 24px;
    }}
    QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {{
        background: {p['text_dim']};
    }}
    QScrollBar::add-line, QScrollBar::sub-line {{
        height: 0px;
        width: 0px;
    }}
    QTabWidget::pane {{
        border: 1px solid {p['border']};
        background-color: {p['panel']};
        border-radius: 5px;
    }}
    QTabBar::tab {{
        background-color: {p['bg']};
        border: 1px solid {p['border']};
        padding: 6px 12px;
        margin-right: 2px;
        color: {p['text_muted']};
        border-top-left-radius: 4px;
        border-top-right-radius: 4px;
    }}
    QTabBar::tab:selected {{
        background-color: {p['panel']};
        border-bottom-color: {p['cyan']};
        color: {p['cyan']};
        font-weight: bold;
    }}
    QSplitter::handle {{
        background-color: {p['border']};
        width: 1px;
        height: 1px;
    }}
    QListWidget {{
        background-color: {p['code_bg']};
        border: 1px solid {p['border']};
        border-radius: 5px;
        padding: 4px;
        alternate-background-color: {p['panel']};
    }}
    QListWidget::item {{
        padding: 6px 8px;
        border-radius: 4px;
    }}
    QListWidget::item:hover {{
        background-color: {p['hover']};
    }}
    QListWidget::item:selected {{
        background-color: {p['panel_alt']};
        color: {p['cyan']};
        font-weight: bold;
    }}
    QToolTip {{
        background-color: {p['panel_alt']};
        color: {p['text']};
        border: 1px solid {p['border_bright']};
        padding: 4px 8px;
        font-size: 11px;
    }}
    """
