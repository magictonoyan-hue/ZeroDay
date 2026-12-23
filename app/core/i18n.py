"""Lightweight live bilingual i18n engine (RU / EN) with Qt signal language_changed."""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from app.config import ROOT_DIR

LOCALES_DIR = ROOT_DIR / "locales"


class I18nManager(QObject):
    language_changed = Signal(str)

    def __init__(self, lang: str = "ru") -> None:
        super().__init__()
        self._dicts: dict[str, dict[str, str]] = {}
        self._lang: str = lang if lang in ("ru", "en") else "ru"
        self.reload()

    def reload(self) -> None:
        for code in ("ru", "en"):
            p = LOCALES_DIR / f"{code}.json"
            if p.exists():
                try:
                    self._dicts[code] = json.loads(p.read_text(encoding="utf-8"))
                except Exception:
                    self._dicts[code] = {}
            else:
                self._dicts[code] = {}

    @property
    def lang(self) -> str:
        return self._lang

    def set_language(self, lang: str) -> None:
        code = lang if lang in ("ru", "en") else "ru"
        if code == self._lang:
            return
        self._lang = code
        self.language_changed.emit(code)

    def t(self, key: str, **kwargs) -> str:
        cur = self._dicts.get(self._lang, {})
        fb = self._dicts.get("ru" if self._lang == "en" else "en", {})
        text = cur.get(key) or fb.get(key) or key
        if kwargs:
            try:
                return text.format(**kwargs)
            except Exception:
                return text
        return text


i18n = I18nManager("ru")


def t(key: str, **kwargs) -> str:
    return i18n.t(key, **kwargs)
