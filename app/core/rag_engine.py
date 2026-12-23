"""100% Offline Local RAG Engine powered by SQLite FTS5 (BM25), aliases & fuzzy fallback."""
from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.config import CONTENT_DIR, DATA_DIR, DB_PATH
from app.core.arsenal_catalog import TOOLS
from app.core.mission_loader import MissionLoader

GLOSSARY_FILE = CONTENT_DIR / "glossary.json"
ERROR_SOLUTIONS_FILE = CONTENT_DIR / "error_solutions.json"
ALIASES_FILE = CONTENT_DIR / "aliases.json"
TOOLKIT_DIR = DATA_DIR / "my_toolkit"

TOKEN_RE = re.compile(r"[a-zA-Zа-яА-ЯёЁ0-9_.\-/]{2,}")


@dataclass
class RagHit:
    chunk_id: str
    source_type: str  # "lesson" | "glossary" | "tool" | "error" | "toolkit"
    source_id: str
    stage_id: int
    title: str
    section: str
    content: str
    score: float


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text)]


def _sanitize_fts_term(term: str) -> str:
    clean = re.sub(r'[^a-zA-Zа-яА-ЯёЁ0-9_]', '', term)
    return clean if len(clean) >= 2 else ""


class RagEngine:
    """Zero-LLM local knowledge base indexer and hybrid retriever (FTS5 BM25 + aliases + fuzzy)."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.aliases: dict[str, list[str]] = {}
        self.error_solutions: dict[str, dict[str, str]] = {}
        self._init_schema()
        self._load_aux_files()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS kb_chunks (
                chunk_id TEXT PRIMARY KEY,
                source_type TEXT NOT NULL,
                source_id TEXT NOT NULL,
                stage_id INTEGER NOT NULL DEFAULT 0,
                lang TEXT NOT NULL DEFAULT 'both',
                title TEXT NOT NULL,
                section TEXT NOT NULL,
                content TEXT NOT NULL
            );

            CREATE VIRTUAL TABLE IF NOT EXISTS kb_chunks_fts USING fts5(
                title,
                section,
                content,
                source_type UNINDEXED,
                lang UNINDEXED,
                chunk_id UNINDEXED,
                tokenize = 'unicode61'
            );

            CREATE TABLE IF NOT EXISTS kb_aliases (
                term TEXT NOT NULL,
                synonym TEXT NOT NULL,
                PRIMARY KEY (term, synonym)
            );
            """
        )
        # Safe migration check: add lang column if upgrading an older DB file
        cols = [r[1] for r in self.conn.execute("PRAGMA table_info(kb_chunks)").fetchall()]
        if "lang" not in cols:
            self.conn.execute("DROP TABLE IF EXISTS kb_chunks")
            self.conn.execute("DROP TABLE IF EXISTS kb_chunks_fts")
            self.conn.executescript(
                """
                CREATE TABLE kb_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    source_type TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    stage_id INTEGER NOT NULL DEFAULT 0,
                    lang TEXT NOT NULL DEFAULT 'both',
                    title TEXT NOT NULL,
                    section TEXT NOT NULL,
                    content TEXT NOT NULL
                );
                CREATE VIRTUAL TABLE kb_chunks_fts USING fts5(
                    title, section, content,
                    source_type UNINDEXED, lang UNINDEXED, chunk_id UNINDEXED,
                    tokenize = 'unicode61'
                );
                """
            )
        self.conn.commit()

    def _load_aux_files(self) -> None:
        if ALIASES_FILE.exists():
            try:
                raw = json.loads(ALIASES_FILE.read_text(encoding="utf-8"))
                self.aliases = {str(k).lower(): [str(v).lower() for v in vals] for k, vals in raw.items()}
            except Exception:
                self.aliases = {}
        if ERROR_SOLUTIONS_FILE.exists():
            try:
                self.error_solutions = json.loads(ERROR_SOLUTIONS_FILE.read_text(encoding="utf-8"))
            except Exception:
                self.error_solutions = {}

    def reindex_all(self, loader: MissionLoader | None = None) -> dict[str, int]:
        """Rebuild the entire local FTS5 knowledge base from lessons, glossary, Arsenal, errors & My Toolkit."""
        self._load_aux_files()
        self.conn.execute("DELETE FROM kb_chunks")
        self.conn.execute("DELETE FROM kb_chunks_fts")
        self.conn.execute("DELETE FROM kb_aliases")

        rows: list[tuple[str, str, str, int, str, str, str]] = []

        # 1. Lessons (chunked into 4 standard blocks + theory)
        ldr = loader or MissionLoader()
        for card in ldr.get_all_cards():
            if not card.implemented:
                continue
            m = ldr.load_mission(card.id)
            if not m:
                continue
            if m.blocks:
                for sec_key, sec_label in (
                    ("simple", "Объяснение"),
                    ("real_life", "В реальной жизни"),
                    ("examples", "Примеры и ошибки"),
                ):
                    txt = str(m.blocks.get(sec_key, "")).strip()
                    if txt:
                        rows.append((f"les_{m.id}_{sec_key}", "lesson", m.id, m.stage, m.title, sec_label, txt))
            elif m.theory_zero:
                rows.append((f"les_{m.id}_theory", "lesson", m.id, m.stage, m.title, "Теория", m.theory_zero))
            if m.diagram_ascii.strip():
                rows.append((f"les_{m.id}_diag", "lesson", m.id, m.stage, m.title, "Схема", m.diagram_ascii))

        # 2. Shared Glossary
        if GLOSSARY_FILE.exists():
            try:
                gl = json.loads(GLOSSARY_FILE.read_text(encoding="utf-8"))
                for term, defn in gl.items():
                    rows.append((f"glo_{term.lower()}", "glossary", term, 0, str(term), "Терминология", str(defn)))
            except Exception:
                pass

        # 3. Arsenal Tools & Cheatsheets
        for t in TOOLS:
            flags_txt = "\n".join(f"{fl}: {desc}" for fl, desc in t.flags)
            content = f"{t.summary}\n{t.deep_dive}\nПример: {t.sample_cmd}\nФлаги:\n{flags_txt}"
            rows.append((f"tool_{t.id}", "tool", t.id, 0, f"{t.name} ({t.category})", "Шпаргалка инструмента", content))

        # 4. Error Solutions DB
        for err_key, info in self.error_solutions.items():
            content = f"Категория: {info.get('category', '')}\nЧто случилось: {info.get('summary', '')}\nКак исправить: {info.get('fix', '')}"
            rows.append((f"err_{err_key.lower()}", "error", err_key, 0, err_key, "Разбор ошибки", content))

        # 5. Player Toolkit Scripts
        if TOOLKIT_DIR.exists():
            for fp in TOOLKIT_DIR.iterdir():
                if fp.is_file() and fp.suffix in (".py", ".sh", ".md", ".txt"):
                    try:
                        txt = fp.read_text(encoding="utf-8")[:2500]
                        rows.append((f"tk_{fp.name}", "toolkit", fp.name, 0, fp.name, "My Toolkit", txt))
                    except Exception:
                        pass

        self.conn.executemany(
            "INSERT OR REPLACE INTO kb_chunks (chunk_id, source_type, source_id, stage_id, lang, title, section, content) VALUES (?, ?, ?, ?, 'ru', ?, ?, ?)",
            rows,
        )
        self.conn.executemany(
            "INSERT INTO kb_chunks_fts (title, section, content, source_type, lang, chunk_id) VALUES (?, ?, ?, ?, 'ru', ?)",
            [(r[4], r[5], r[6], r[1], r[0]) for r in rows],
        )

        # Store aliases
        alias_rows = [(k, s) for k, syns in self.aliases.items() for s in syns]
        self.conn.executemany("INSERT OR IGNORE INTO kb_aliases (term, synonym) VALUES (?, ?)", alias_rows)
        # Safe migration check: add lang column if upgrading an older DB file
        cols = [r[1] for r in self.conn.execute("PRAGMA table_info(kb_chunks)").fetchall()]
        if "lang" not in cols:
            self.conn.execute("DROP TABLE IF EXISTS kb_chunks")
            self.conn.execute("DROP TABLE IF EXISTS kb_chunks_fts")
            self.conn.executescript(
                """
                CREATE TABLE kb_chunks (
                    chunk_id TEXT PRIMARY KEY,
                    source_type TEXT NOT NULL,
                    source_id TEXT NOT NULL,
                    stage_id INTEGER NOT NULL DEFAULT 0,
                    lang TEXT NOT NULL DEFAULT 'both',
                    title TEXT NOT NULL,
                    section TEXT NOT NULL,
                    content TEXT NOT NULL
                );
                CREATE VIRTUAL TABLE kb_chunks_fts USING fts5(
                    title, section, content,
                    source_type UNINDEXED, lang UNINDEXED, chunk_id UNINDEXED,
                    tokenize = 'unicode61'
                );
                """
            )
        self.conn.commit()
        return self.get_stats()

    def get_stats(self) -> dict[str, int]:
        total = int(self.conn.execute("SELECT COUNT(*) FROM kb_chunks").fetchone()[0])
        by_type = {
            r[0]: int(r[1])
            for r in self.conn.execute("SELECT source_type, COUNT(*) FROM kb_chunks GROUP BY source_type").fetchall()
        }
        aliases_cnt = int(self.conn.execute("SELECT COUNT(*) FROM kb_aliases").fetchone()[0])
        return {
            "total": total,
            "lessons": by_type.get("lesson", 0),
            "glossary": by_type.get("glossary", 0),
            "tools": by_type.get("tool", 0),
            "errors": by_type.get("error", 0),
            "toolkit": by_type.get("toolkit", 0),
            "aliases": aliases_cnt,
        }

    def expand_query(self, query: str) -> list[str]:
        q_low = query.lower()
        tokens = _tokenize(q_low)
        expanded = list(tokens)
        for key, syns in self.aliases.items():
            if key in q_low:
                expanded.extend(syns)
            elif any(s in q_low for s in syns):
                expanded.append(key)
        # Deduplicate while preserving order
        seen: set[str] = set()
        out: list[str] = []
        for t in expanded:
            s = _sanitize_fts_term(t)
            if s and s not in seen:
                seen.add(s)
                out.append(s)
        return out

    def search(
        self,
        query: str,
        source_filter: str = "all",  # all | current_lesson | glossary | tool | error | toolkit
        active_module_id: str = "",
        active_stage_id: int = 0,
        limit: int = 6,
        preferred_lang: str = "ru",
    ) -> list[RagHit]:
        terms = self.expand_query(query)
        if not terms:
            return []

        fts_query = " OR ".join(f'"{t}"*' for t in terms[:12])
        sql = """
            SELECT c.chunk_id, c.source_type, c.source_id, c.stage_id, c.lang, c.title, c.section, c.content,
                   bm25(kb_chunks_fts, 4.0, 1.5, 1.0) AS rank_score
            FROM kb_chunks_fts
            JOIN kb_chunks c ON c.chunk_id = kb_chunks_fts.chunk_id
            WHERE kb_chunks_fts MATCH ?
        """
        params: list[Any] = [fts_query]
        if source_filter == "current_lesson" and active_module_id:
            sql += " AND c.source_type = 'lesson' AND c.source_id = ?"
            params.append(active_module_id)
        elif source_filter in ("glossary", "tool", "error", "toolkit", "lesson"):
            sql += " AND c.source_type = ?"
            params.append(source_filter)
        sql += " ORDER BY rank_score LIMIT ?"
        params.append(max(limit * 3, 18))

        hits: list[RagHit] = []
        try:
            rows = self.conn.execute(sql, params).fetchall()
            for r in rows:
                # Note: SQLite bm25() is lower=better (negative), so invert for boost math
                base_score = -float(r["rank_score"])
                if active_module_id and r["source_id"] == active_module_id:
                    base_score += 3.5
                elif active_stage_id and int(r["stage_id"]) == active_stage_id:
                    base_score += 1.2
                if r["lang"] in (preferred_lang, "both"):
                    base_score += 0.6
                hits.append(RagHit(
                    chunk_id=r["chunk_id"],
                    source_type=r["source_type"],
                    source_id=r["source_id"],
                    stage_id=int(r["stage_id"]),
                    title=r["title"],
                    section=r["section"],
                    content=r["content"],
                    score=round(base_score, 3),
                ))
        except sqlite3.OperationalError:
            hits = []

        # Lightweight fuzzy / substring fallback if FTS returned nothing
        if not hits:
            q_low = query.lower().strip()
            all_rows = self.conn.execute("SELECT * FROM kb_chunks").fetchall()
            for r in all_rows:
                if source_filter == "current_lesson" and not (r["source_type"] == "lesson" and r["source_id"] == active_module_id):
                    continue
                if source_filter in ("glossary", "tool", "error", "toolkit", "lesson") and r["source_type"] != source_filter:
                    continue
                hay = f"{r['title']} {r['content']}".lower()
                match_score = sum(1.5 for t in terms if t in hay)
                if q_low and q_low in hay:
                    match_score += 2.0
                if match_score > 0:
                    hits.append(RagHit(
                        chunk_id=r["chunk_id"], source_type=r["source_type"], source_id=r["source_id"],
                        stage_id=int(r["stage_id"]), title=r["title"], section=r["section"],
                        content=r["content"], score=match_score,
                    ))

        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:limit]

    def close(self) -> None:
        self.conn.close()
