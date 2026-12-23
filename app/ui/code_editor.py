"""Code IDE widget with line numbers, syntax highlighting (Python/C/Bash/SQL) and test runner."""
from __future__ import annotations

import re

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextDocument,
    QTextFormat,
)
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.config import PALETTE
from app.core.models import Mission, VerifyResult


class MultiLangHighlighter(QSyntaxHighlighter):
    def __init__(self, document: QTextDocument, language: str = "python") -> None:
        super().__init__(document)
        self.rules: list[tuple[re.Pattern[str], QTextCharFormat]] = []
        self.set_language(language)

    def _fmt(self, color: str, bold: bool = False, italic: bool = False) -> QTextCharFormat:
        f = QTextCharFormat()
        f.setForeground(QColor(color))
        if bold:
            f.setFontWeight(QFont.Weight.Bold)
        if italic:
            f.setFontItalic(True)
        return f

    def set_language(self, language: str) -> None:
        lang = language.lower()
        kw_fmt = self._fmt(PALETTE["cyan"], bold=True)
        fn_fmt = self._fmt(PALETTE["green"], bold=True)
        str_fmt = self._fmt(PALETTE["amber"])
        num_fmt = self._fmt(PALETTE["purple"])
        cmt_fmt = self._fmt(PALETTE["text_muted"], italic=True)

        keywords_map = {
            "python": r"\b(and|as|assert|break|class|continue|def|elif|else|except|False|finally|for|from|global|if|import|in|is|lambda|None|not|or|pass|raise|return|True|try|while|with|yield)\b",
            "bash": r"\b(if|then|else|elif|fi|for|while|do|done|case|esac|function|return|exit|export|local|echo|grep|cat|ls|cd|chmod|find|awk|sed|cut|sort|uniq|head|tail|wc|ps)\b",
            "c": r"\b(int|char|void|float|double|long|short|unsigned|signed|struct|typedef|return|if|else|for|while|do|switch|case|break|continue|sizeof|const|static|include|define)\b",
            "sql": r"\b(SELECT|FROM|WHERE|INSERT|INTO|VALUES|UPDATE|SET|DELETE|CREATE|TABLE|DROP|ALTER|JOIN|LEFT|RIGHT|INNER|ON|GROUP|BY|ORDER|LIMIT|AND|OR|NOT|NULL|PRIMARY|KEY|AS|COUNT|SUM)\b",
        }
        self.rules = []
        kw_pattern = keywords_map.get(lang, keywords_map["python"])
        flags = re.IGNORECASE if lang == "sql" else 0
        self.rules.append((re.compile(kw_pattern, flags), kw_fmt))
        self.rules.append((re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*(?=\s*\()"), fn_fmt))
        self.rules.append((re.compile(r"\b\d+(\.\d+)?\b"), num_fmt))
        self.rules.append((re.compile(r"\"[^\"]*\"|'[^']*'"), str_fmt))

        if lang == "c":
            self.rules.append((re.compile(r"//[^\n]*"), cmt_fmt))
        elif lang == "sql":
            self.rules.append((re.compile(r"--[^\n]*"), cmt_fmt))
        else:
            self.rules.append((re.compile(r"#[^\n]*"), cmt_fmt))
        self.rehighlight()

    def highlightBlock(self, text: str) -> None:
        for pattern, fmt in self.rules:
            for match in pattern.finditer(text):
                self.setFormat(match.start(), match.end() - match.start(), fmt)


class LineNumberArea(QWidget):
    def __init__(self, editor: CodePlainTextEdit) -> None:
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self) -> QSize:
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event) -> None:
        self.editor.line_number_area_paint_event(event)


class CodePlainTextEdit(QPlainTextEdit):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self._highlight_current_line)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 4)
        self.update_line_number_area_width(0)
        self._highlight_current_line()

    def _highlight_current_line(self) -> None:
        selections = []
        if not self.isReadOnly():
            sel = QTextEdit.ExtraSelection()
            sel.format.setBackground(QColor("#142030"))
            sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            sel.cursor = self.textCursor()
            sel.cursor.clearSelection()
            selections.append(sel)
        self.setExtraSelections(selections)

    def line_number_area_width(self) -> int:
        digits = max(2, len(str(max(1, self.blockCount()))))
        return 14 + self.fontMetrics().horizontalAdvance("9") * digits

    def update_line_number_area_width(self, _count: int) -> None:
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def update_line_number_area(self, rect: QRect, dy: int) -> None:
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(0, rect.y(), self.line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area_width(), cr.height()))

    def line_number_area_paint_event(self, event) -> None:
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor(PALETTE["panel"]))
        block = self.firstVisibleBlock()
        block_num = block.blockNumber()
        top = round(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + round(self.blockBoundingRect(block).height())
        painter.setPen(QColor(PALETTE["text_muted"]))

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.drawText(
                    0,
                    top,
                    self.line_number_area.width() - 6,
                    self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight,
                    str(block_num + 1),
                )
            block = block.next()
            top = bottom
            bottom = top + round(self.blockBoundingRect(block).height())
            block_num += 1


class CodeEditorWidget(QWidget):
    run_requested = Signal(str)
    verify_requested = Signal(str)
    reset_requested = Signal()
    code_changed = Signal(str)
    save_toolkit_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(8)

        header = QHBoxLayout()
        self.file_lbl = QLabel("CODE IDE // solution.py")
        self.file_lbl.setObjectName("sectionTitle")
        self.lang_lbl = QLabel("[PYTHON]")
        self.lang_lbl.setStyleSheet(f"color: {PALETTE['amber']}; font-weight: bold;")

        reset_btn = QPushButton("Сбросить шаблон")
        reset_btn.clicked.connect(self.reset_requested.emit)
        tk_btn = QPushButton("💾 В My Toolkit")
        tk_btn.clicked.connect(lambda: self.save_toolkit_requested.emit(self.get_code()))
        run_btn = QPushButton("▶ RUN")
        run_btn.setObjectName("runBtn")
        run_btn.clicked.connect(lambda: self.run_requested.emit(self.get_code()))
        verify_btn = QPushButton("✓ ПРОВЕРИТЬ (verify.py)")
        verify_btn.setObjectName("verifyBtn")
        verify_btn.clicked.connect(lambda: self.verify_requested.emit(self.get_code()))

        header.addWidget(self.file_lbl)
        header.addWidget(self.lang_lbl)
        header.addStretch()
        header.addWidget(tk_btn)
        header.addWidget(reset_btn)
        header.addWidget(run_btn)
        header.addWidget(verify_btn)
        root.addLayout(header)

        splitter = QSplitter(Qt.Orientation.Vertical)

        self.editor = CodePlainTextEdit()
        self.editor.textChanged.connect(lambda: self.code_changed.emit(self.get_code()))
        self.highlighter = MultiLangHighlighter(self.editor.document(), "python")
        splitter.addWidget(self.editor)

        bottom = QFrame()
        bottom.setObjectName("panel")
        b_layout = QVBoxLayout(bottom)
        b_layout.setContentsMargins(8, 6, 8, 6)
        b_lbl = QLabel("ВЫВОД И РЕЗУЛЬТАТЫ ТЕСТОВ")
        b_lbl.setStyleSheet(f"color: {PALETTE['cyan']}; font-size: 12px; font-weight: bold;")
        b_layout.addWidget(b_lbl)
        self.console = QTextBrowser()
        self.console.setMinimumHeight(130)
        b_layout.addWidget(self.console)
        splitter.addWidget(bottom)

        splitter.setSizes([420, 200])
        root.addWidget(splitter, 1)

    def load_mission(self, mission: Mission, code: str) -> None:
        self.file_lbl.setText(f"CODE IDE // {mission.target_file}")
        self.lang_lbl.setText(f"[{mission.language.upper()}]")
        self.highlighter.set_language(mission.language)
        self.editor.blockSignals(True)
        self.editor.setPlainText(code)
        self.editor.blockSignals(False)
        self.console.setHtml(
            f"<span style='color:{PALETTE['text_muted']}'>Готово к запуску. Нажми <b>▶ RUN</b> или <b>✓ ПРОВЕРИТЬ</b>.</span>"
        )

    def get_code(self) -> str:
        return self.editor.toPlainText()

    def set_code(self, code: str) -> None:
        self.editor.blockSignals(True)
        self.editor.setPlainText(code)
        self.editor.blockSignals(False)

    def show_run_output(self, rc: int, stdout: str, stderr: str) -> None:
        import html

        status_color = PALETTE["green"] if rc == 0 else PALETTE["red"]
        parts = [f"<b style='color:{status_color}'>Код выхода: {rc}</b>"]
        if stdout:
            parts.append(f"<pre style='color:{PALETTE['green']};margin:6px 0;'>{html.escape(stdout)}</pre>")
        if stderr:
            parts.append(f"<pre style='color:{PALETTE['red']};margin:6px 0;'>{html.escape(stderr)}</pre>")
        if not stdout and not stderr:
            parts.append(f"<div style='color:{PALETTE['text_muted']}'>(пустой вывод)</div>")
        self.console.setHtml("".join(parts))

    def show_verify_result(self, result: VerifyResult, delta_xp: int) -> None:
        import html

        banner_color = PALETTE["green"] if result.passed else PALETTE["red"]
        banner_text = (
            f"✓ МИССИЯ ВЫПОЛНЕНА! ({result.score}/{result.max_score})  +{delta_xp} XP"
            if result.passed
            else f"✗ ТЕСТЫ НЕ ПРОЙДЕНЫ ({result.score}/{result.max_score})"
        )
        rows = [f"<div style='color:{banner_color};font-weight:bold;font-size:14px;margin-bottom:6px;'>{banner_text}</div>"]
        for chk in result.checks:
            icon = "✓" if chk.passed else "✗"
            col = PALETTE["green"] if chk.passed else PALETTE["red"]
            rows.append(
                f"<div style='margin:2px 0;'><span style='color:{col};font-weight:bold;'>{icon} {html.escape(chk.name)}</span> "
                f"<span style='color:{PALETTE['text_muted']}'>— {html.escape(chk.message)}</span></div>"
            )
        if result.stderr:
            rows.append(f"<pre style='color:{PALETTE['red']};margin-top:8px;'>{html.escape(result.stderr)}</pre>")
        self.console.setHtml("".join(rows))
