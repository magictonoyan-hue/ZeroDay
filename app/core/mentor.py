"""Offline VEX Mentor powered by Local RAG (SQLite FTS5 BM25 + error_solutions.json + aliases)."""
from __future__ import annotations

import re

from app.config import DIFFICULTY_MODES
from app.core.models import Mission
from app.core.rag_engine import RagEngine, RagHit


class VexMentor:
    """Zero-LLM mentor assembling structured, exact answers from the Local RAG index."""

    def __init__(self, rag: RagEngine | None = None) -> None:
        self.rag = rag or RagEngine()

    def extract_error_type(self, raw_error: str) -> str:
        if not raw_error:
            return "Unknown"
        low = raw_error.lower()
        for err_key in self.rag.error_solutions:
            if err_key.lower() in low:
                return err_key
        m = re.search(r"([A-Za-z]+Error):", raw_error)
        return m.group(1) if m else "LogicError"

    def explain_error(self, raw_error: str, difficulty: str) -> str:
        if not raw_error.strip():
            return "VEX: Ошибок не обнаружено. Нажми RUN или ПРОВЕРИТЬ, и я разберу вывод."

        line_hint = ""
        m_line = re.search(r"line\s+(\d+)", raw_error, flags=re.IGNORECASE)
        if m_line:
            line_hint = f" (строка ~{m_line.group(1)})"

        low = raw_error.lower()
        for err_key, info in self.rag.error_solutions.items():
            if err_key.lower() in low:
                if difficulty == "master":
                    return f"VEX [MASTER]: Класс ошибки `{err_key}`{line_hint}. Подсказки отключены — проанализируй stderr."
                if difficulty == "bachelor":
                    return f"VEX: `{err_key}`{line_hint} — {info.get('summary', '')}"
                return (
                    f"VEX [Разбор ошибки из локальной базы]\n"
                    f"• Тип: `{err_key}`{line_hint} [{info.get('category', 'general')}]\n"
                    f"• Что случилось: {info.get('summary', '')}\n"
                    f"• Как исправить: {info.get('fix', '')}"
                )

        # Fallback to RAG search on stderr tokens
        hits = self.rag.search(raw_error[:180], source_filter="error", limit=2)
        if hits:
            h = hits[0]
            return f"VEX [RAG]: Похожая ошибка — **{h.title}**\n{h.content}"

        return (
            f"VEX: Возникла ошибка выполнения{line_hint}.\n"
            f"Фрагмент stderr:\n{raw_error[:320]}\n"
            f"Совет: читай traceback снизу вверх — последняя строка указывает причину."
        )

    def get_hint(self, mission: Mission, difficulty: str, used_count: int) -> tuple[bool, str, int]:
        max_hints = int(DIFFICULTY_MODES.get(difficulty, DIFFICULTY_MODES["zero"])["max_hints"])
        if max_hints == 0:
            return False, "VEX [MASTER]: В режиме Zero-Day подсказки отключены.", 0

        available = min(max_hints, len(mission.hints))
        if used_count >= max_hints:
            return False, f"VEX: Лимит подсказок для режима `{DIFFICULTY_MODES[difficulty]['label']}` исчерпан ({max_hints}/{max_hints}).", 0

        if used_count >= len(mission.hints):
            return False, "VEX: Все подсказки для этой миссии уже открыты. Попробуй «Напомнить теорию текущего урока».", 0

        hint_text = mission.hints[used_count]
        remaining = max(0, available - (used_count + 1))
        return True, f"VEX [Подсказка {used_count + 1}/{available}]:\n{hint_text}", remaining

    def search_structured(
        self,
        question: str,
        mission: Mission | None,
        difficulty: str,
        last_error: str,
        source_filter: str = "all",
    ) -> tuple[str, list[RagHit]]:
        """Assemble a clean, non-LLM structured answer + matching RagHit sources."""
        q = question.strip()
        q_low = q.lower()

        if any(w in q_low for w in ("последнюю ошиб", "почему ошиб", "traceback")):
            return self.explain_error(last_error, difficulty), []

        if "ответ" in q_low or "готовое решение" in q_low:
            return "VEX: Готовый ответ я не выдаю. Нажми «Подсказка» или задай вопрос по конкретному термину/флагу.", []

        hits = self.rag.search(
            q,
            source_filter=source_filter,
            active_module_id=mission.id if mission else "",
            active_stage_id=mission.stage if mission else 0,
            limit=4,
        )
        if not hits:
            return (
                "VEX [Local RAG]: Точных совпадений не найдено.\n"
                "Попробуй короткий запрос: `grep`, `chmod`, `nmap`, `sqlmap`, `CIDR`, `KeyError`.",
                [],
            )

        lines = [f"VEX [Local RAG · найдено {len(hits)}]:"]
        for i, h in enumerate(hits, 1):
            snippet = h.content.strip().replace("\n", " ")
            if len(snippet) > 220:
                snippet = snippet[:217] + "..."
            tag = {"lesson": "УРОК", "glossary": "ГЛОССАРИЙ", "tool": "ИНСТРУМЕНТ", "error": "ОШИБКА", "toolkit": "TOOLKIT"}.get(h.source_type, h.source_type.upper())
            lines.append(f"{i}. [{tag}] {h.title} ({h.section})\n   {snippet}")
        return "\n\n".join(lines), hits

    def answer_question(self, question: str, mission: Mission | None, difficulty: str, last_error: str) -> str:
        text, _ = self.search_structured(question, mission, difficulty, last_error, source_filter="all")
        return text
