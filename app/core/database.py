"""SQLite persistence layer for progress, XP, player code, error stats and VEX history."""
from __future__ import annotations

import json
import shutil
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import DB_PATH


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or DB_PATH
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _backup_db(self) -> None:
        """Create a simple progress.db.bak snapshot before saving progress."""
        try:
            if self.db_path.exists():
                self.conn.commit()
                shutil.copy2(self.db_path, self.db_path.with_suffix(".db.bak"))
        except Exception:
            pass

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                player_name TEXT NOT NULL DEFAULT 'Operator',
                xp INTEGER NOT NULL DEFAULT 0,
                difficulty TEXT NOT NULL DEFAULT 'zero',
                active_module_id TEXT NOT NULL DEFAULT 'm01_files_and_paths',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS module_progress (
                module_id TEXT PRIMARY KEY,
                status TEXT NOT NULL DEFAULT 'unlocked',  -- unlocked | in_progress | completed
                attempts INTEGER NOT NULL DEFAULT 0,
                best_score INTEGER NOT NULL DEFAULT 0,
                hints_used INTEGER NOT NULL DEFAULT 0,
                xp_awarded INTEGER NOT NULL DEFAULT 0,
                completed_mode TEXT,
                completed_at TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS saved_code (
                module_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                content TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (module_id, filename)
            );

            CREATE TABLE IF NOT EXISTS error_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module_id TEXT NOT NULL,
                error_type TEXT NOT NULL,
                message TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS attempts_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module_id TEXT NOT NULL,
                mode TEXT NOT NULL,
                passed INTEGER NOT NULL,
                score INTEGER NOT NULL,
                max_score INTEGER NOT NULL,
                details_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS mentor_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                module_id TEXT NOT NULL,
                sender TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS character (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                created INTEGER NOT NULL DEFAULT 0,
                name TEXT NOT NULL DEFAULT 'Алекс',
                handle TEXT NOT NULL DEFAULT 'operator',
                outfit TEXT NOT NULL DEFAULT 'hoodie',
                hair TEXT NOT NULL DEFAULT 'short',
                accessory TEXT NOT NULL DEFAULT 'headphones',
                accent_color TEXT NOT NULL DEFAULT '#00f59b',
                room_theme TEXT NOT NULL DEFAULT 'beginner',
                quick_start INTEGER NOT NULL DEFAULT 0,
                sound_enabled INTEGER NOT NULL DEFAULT 1,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS needs (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                energy REAL NOT NULL DEFAULT 88.0,
                focus REAL NOT NULL DEFAULT 84.0,
                mood REAL NOT NULL DEFAULT 80.0,
                caffeine REAL NOT NULL DEFAULT 25.0,
                session_minutes REAL NOT NULL DEFAULT 0.0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS room_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                time_of_day TEXT NOT NULL DEFAULT 'evening',  -- morning | day | evening | night
                weather TEXT NOT NULL DEFAULT 'rain',         -- clear | rain
                credits INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS modules (
                module_id TEXT PRIMARY KEY,
                track_id INTEGER NOT NULL,
                number INTEGER NOT NULL,
                title TEXT NOT NULL,
                kind TEXT NOT NULL,
                language TEXT NOT NULL,
                implemented INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS practice_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                passed INTEGER NOT NULL,
                xp_awarded INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS skill_tree (
                skill TEXT PRIMARY KEY,
                level INTEGER NOT NULL DEFAULT 1,
                xp INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tools_progress (
                tool_id TEXT PRIMARY KEY,
                runs INTEGER NOT NULL DEFAULT 0,
                completed INTEGER NOT NULL DEFAULT 0,
                last_cmd TEXT NOT NULL DEFAULT '',
                xp_awarded INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tool_achievements (
                achievement_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                tool_id TEXT NOT NULL,
                unlocked_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS evidence_boards (
                board_id TEXT PRIMARY KEY,
                nodes_json TEXT NOT NULL DEFAULT '[]',
                edges_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS incident_reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                board_id TEXT NOT NULL,
                entry_point TEXT NOT NULL,
                affected_nodes TEXT NOT NULL,
                root_cause TEXT NOT NULL,
                iocs TEXT NOT NULL,
                patches TEXT NOT NULL,
                recommendations TEXT NOT NULL,
                grade TEXT NOT NULL,
                score INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS player_toolkit (
                script_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                filename TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                tags TEXT NOT NULL DEFAULT '',
                code TEXT NOT NULL,
                version INTEGER NOT NULL DEFAULT 1,
                uses_count INTEGER NOT NULL DEFAULT 0,
                saved_minutes INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS error_telemetry (
                skill TEXT PRIMARY KEY,
                error_count INTEGER NOT NULL DEFAULT 0,
                last_detail TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS review_queue (
                skill TEXT PRIMARY KEY,
                interval_sessions INTEGER NOT NULL DEFAULT 1,
                due_session INTEGER NOT NULL DEFAULT 1,
                mastered INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS bounty_contracts (
                contract_id TEXT PRIMARY KEY,
                client TEXT NOT NULL,
                title TEXT NOT NULL,
                story TEXT NOT NULL,
                category TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                reward_cr INTEGER NOT NULL,
                reward_rep INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS achievements (
                achievement_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                kind TEXT NOT NULL DEFAULT 'general',
                unlocked_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS player_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS npc_relations (
                npc_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                role TEXT NOT NULL,
                trust INTEGER NOT NULL DEFAULT 50,
                mood TEXT NOT NULL DEFAULT 'Нейтральное',
                last_message TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS story_choices (
                choice_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                decision TEXT NOT NULL,
                npc_id TEXT NOT NULL,
                trust_delta INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS world_news (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                headline TEXT NOT NULL,
                body TEXT NOT NULL,
                tag TEXT NOT NULL DEFAULT 'ATX-NEWS',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS defense_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scenario TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                uptime_left REAL NOT NULL,
                blocked_waves INTEGER NOT NULL,
                total_waves INTEGER NOT NULL,
                won INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sigma_rules (
                rule_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                yaml_text TEXT NOT NULL,
                tp INTEGER NOT NULL DEFAULT 0,
                fn INTEGER NOT NULL DEFAULT 0,
                fp INTEGER NOT NULL DEFAULT 0,
                passed INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS stride_models (
                node_id TEXT PRIMARY KEY,
                threats_json TEXT NOT NULL DEFAULT '[]',
                mitigation TEXT NOT NULL DEFAULT '',
                score INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS osint_cases (
                case_id TEXT PRIMARY KEY,
                verdict TEXT NOT NULL,
                iocs_json TEXT NOT NULL DEFAULT '[]',
                passed INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS opsec_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source TEXT NOT NULL,
                command TEXT NOT NULL,
                noise_score INTEGER NOT NULL,
                trace_note TEXT NOT NULL,
                quiet_tip TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS killchain_progress (
                scenario_id TEXT PRIMARY KEY,
                stage_idx INTEGER NOT NULL DEFAULT 0,
                mode TEXT NOT NULL DEFAULT 'red',
                completed INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            """
        )
        now = _utc_now()
        self.conn.execute(
            """
            INSERT OR IGNORE INTO profile (id, player_name, xp, difficulty, active_module_id, created_at, updated_at)
            VALUES (1, 'Operator', 0, 'zero', 'm01_files_and_paths', ?, ?)
            """,
            (now, now),
        )
        self.conn.execute(
            """
            INSERT OR IGNORE INTO character (id, created, name, handle, outfit, hair, accessory, accent_color, room_theme, quick_start, sound_enabled, updated_at)
            VALUES (1, 0, 'Алекс', 'operator', 'hoodie', 'short', 'headphones', '#00f59b', 'beginner', 0, 1, ?)
            """,
            (now,),
        )
        self.conn.execute(
            """
            INSERT OR IGNORE INTO needs (id, energy, focus, mood, caffeine, session_minutes, updated_at)
            VALUES (1, 88.0, 84.0, 80.0, 25.0, 0.0, ?)
            """,
            (now,),
        )
        self.conn.execute(
            """
            INSERT OR IGNORE INTO room_state (id, time_of_day, weather, credits, updated_at)
            VALUES (1, 'evening', 'rain', 0, ?)
            """,
            (now,),
        )
        self.conn.commit()

    def get_profile(self) -> dict[str, Any]:
        row = self.conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        return dict(row) if row else {"player_name": "Operator", "xp": 0, "difficulty": "zero", "active_module_id": "m01_files_and_paths"}

    def set_difficulty(self, mode: str) -> None:
        self.conn.execute(
            "UPDATE profile SET difficulty = ?, updated_at = ? WHERE id = 1",
            (mode, _utc_now()),
        )
        self.conn.commit()

    def set_active_module(self, module_id: str) -> None:
        self.conn.execute(
            "UPDATE profile SET active_module_id = ?, updated_at = ? WHERE id = 1",
            (module_id, _utc_now()),
        )
        self.conn.commit()

    def add_xp(self, amount: int) -> int:
        if amount <= 0:
            return int(self.get_profile()["xp"])
        now = _utc_now()
        self.conn.execute(
            "UPDATE profile SET xp = xp + ?, updated_at = ? WHERE id = 1",
            (amount, now),
        )
        self.conn.execute(
            "UPDATE room_state SET credits = credits + ?, updated_at = ? WHERE id = 1",
            (amount // 2, now),
        )
        self.conn.commit()
        return int(self.get_profile()["xp"])

    def get_module_progress(self, module_id: str) -> dict[str, Any]:
        row = self.conn.execute(
            "SELECT * FROM module_progress WHERE module_id = ?", (module_id,)
        ).fetchone()
        if row:
            return dict(row)
        return {
            "module_id": module_id,
            "status": "unlocked",
            "attempts": 0,
            "best_score": 0,
            "hints_used": 0,
            "xp_awarded": 0,
            "completed_mode": None,
            "completed_at": None,
        }

    def get_all_progress(self) -> dict[str, dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM module_progress").fetchall()
        return {r["module_id"]: dict(r) for r in rows}

    def record_hint_used(self, module_id: str) -> int:
        now = _utc_now()
        prog = self.get_module_progress(module_id)
        hints_used = int(prog["hints_used"]) + 1
        self.conn.execute(
            """
            INSERT INTO module_progress (module_id, status, hints_used, updated_at)
            VALUES (?, 'in_progress', ?, ?)
            ON CONFLICT(module_id) DO UPDATE SET
                hints_used = excluded.hints_used,
                updated_at = excluded.updated_at
            """,
            (module_id, hints_used, now),
        )
        self.conn.commit()
        return hints_used

    def record_attempt(
        self,
        module_id: str,
        mode: str,
        passed: bool,
        score: int,
        max_score: int,
        base_xp: int,
        xp_multiplier: float,
        checks_data: list[dict[str, Any]],
    ) -> int:
        """Record verification attempt. Return newly awarded XP (0 if already awarded >= this)."""
        self._backup_db()
        now = _utc_now()
        prog = self.get_module_progress(module_id)
        attempts = int(prog["attempts"]) + 1
        best_score = max(int(prog["best_score"]), score)
        prev_xp_awarded = int(prog["xp_awarded"])

        status = prog["status"]
        completed_mode = prog["completed_mode"]
        completed_at = prog["completed_at"]
        delta_xp = 0
        new_xp_awarded = prev_xp_awarded

        if passed:
            status = "completed"
            completed_mode = mode
            completed_at = completed_at or now
            target_xp = int(round(base_xp * xp_multiplier))
            if target_xp > prev_xp_awarded:
                delta_xp = target_xp - prev_xp_awarded
                new_xp_awarded = target_xp
                self.add_xp(delta_xp)
        elif status != "completed":
            status = "in_progress"

        self.conn.execute(
            """
            INSERT INTO module_progress (
                module_id, status, attempts, best_score, hints_used,
                xp_awarded, completed_mode, completed_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(module_id) DO UPDATE SET
                status = excluded.status,
                attempts = excluded.attempts,
                best_score = excluded.best_score,
                xp_awarded = excluded.xp_awarded,
                completed_mode = excluded.completed_mode,
                completed_at = excluded.completed_at,
                updated_at = excluded.updated_at
            """,
            (
                module_id,
                status,
                attempts,
                best_score,
                int(prog["hints_used"]),
                new_xp_awarded,
                completed_mode,
                completed_at,
                now,
            ),
        )
        self.conn.execute(
            """
            INSERT INTO attempts_log (module_id, mode, passed, score, max_score, details_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (module_id, mode, 1 if passed else 0, score, max_score, json.dumps(checks_data, ensure_ascii=False), now),
        )
        self.conn.commit()
        return delta_xp

    def save_code(self, module_id: str, filename: str, content: str) -> None:
        self.conn.execute(
            """
            INSERT INTO saved_code (module_id, filename, content, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(module_id, filename) DO UPDATE SET
                content = excluded.content,
                updated_at = excluded.updated_at
            """,
            (module_id, filename, content, _utc_now()),
        )
        self.conn.commit()

    def load_code(self, module_id: str, filename: str) -> str | None:
        row = self.conn.execute(
            "SELECT content FROM saved_code WHERE module_id = ? AND filename = ?",
            (module_id, filename),
        ).fetchone()
        return str(row["content"]) if row else None

    def record_error(self, module_id: str, error_type: str, message: str, difficulty: str) -> None:
        self.conn.execute(
            """
            INSERT INTO error_stats (module_id, error_type, message, difficulty, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (module_id, error_type, message[:2000], difficulty, _utc_now()),
        )
        self.conn.commit()

    def get_error_summary(self, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT error_type, COUNT(*) as count
            FROM error_stats
            GROUP BY error_type
            ORDER BY count DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def add_mentor_message(self, module_id: str, sender: str, content: str) -> None:
        self.conn.execute(
            "INSERT INTO mentor_messages (module_id, sender, content, created_at) VALUES (?, ?, ?, ?)",
            (module_id, sender, content, _utc_now()),
        )
        self.conn.commit()

    def get_mentor_messages(self, module_id: str, limit: int = 40) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            """
            SELECT sender, content, created_at
            FROM mentor_messages
            WHERE module_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (module_id, limit),
        ).fetchall()
        return [dict(r) for r in reversed(rows)]

    def get_stats(self) -> dict[str, Any]:
        completed = self.conn.execute(
            "SELECT COUNT(*) AS c FROM module_progress WHERE status = 'completed'"
        ).fetchone()["c"]
        attempts = self.conn.execute("SELECT COUNT(*) AS c FROM attempts_log").fetchone()["c"]
        errors = self.conn.execute("SELECT COUNT(*) AS c FROM error_stats").fetchone()["c"]
        return {"completed": int(completed), "attempts": int(attempts), "errors": int(errors)}

    # --- Character, Needs & Room State ---
    def get_character(self) -> dict[str, Any]:
        row = self.conn.execute("SELECT * FROM character WHERE id = 1").fetchone()
        return dict(row) if row else {
            "created": 0, "name": "Алекс", "handle": "operator",
            "outfit": "hoodie", "hair": "short", "accessory": "headphones",
            "accent_color": "#00f59b", "room_theme": "beginner",
            "quick_start": 0, "sound_enabled": 1,
        }

    def save_character(
        self,
        name: str,
        handle: str,
        outfit: str,
        hair: str,
        accessory: str,
        accent_color: str,
        room_theme: str,
        quick_start: bool | None = None,
        sound_enabled: bool | None = None,
        mark_created: bool = True,
    ) -> None:
        cur = self.get_character()
        qs = int(quick_start) if quick_start is not None else int(cur.get("quick_start", 0))
        se = int(sound_enabled) if sound_enabled is not None else int(cur.get("sound_enabled", 1))
        created = 1 if mark_created else int(cur.get("created", 0))
        now = _utc_now()
        self.conn.execute(
            """
            UPDATE character SET
                created = ?, name = ?, handle = ?, outfit = ?, hair = ?,
                accessory = ?, accent_color = ?, room_theme = ?,
                quick_start = ?, sound_enabled = ?, updated_at = ?
            WHERE id = 1
            """,
            (created, name.strip() or "Алекс", handle.strip() or "operator", outfit, hair, accessory, accent_color, room_theme, qs, se, now),
        )
        self.conn.execute(
            "UPDATE profile SET player_name = ?, updated_at = ? WHERE id = 1",
            (handle.strip() or name.strip() or "Operator", now),
        )
        self.conn.commit()

    def set_character_preferences(self, quick_start: bool | None = None, sound_enabled: bool | None = None) -> None:
        cur = self.get_character()
        qs = int(quick_start) if quick_start is not None else int(cur.get("quick_start", 0))
        se = int(sound_enabled) if sound_enabled is not None else int(cur.get("sound_enabled", 1))
        self.conn.execute(
            "UPDATE character SET quick_start = ?, sound_enabled = ?, updated_at = ? WHERE id = 1",
            (qs, se, _utc_now()),
        )
        self.conn.commit()

    def get_needs(self) -> dict[str, float]:
        row = self.conn.execute("SELECT energy, focus, mood, caffeine, session_minutes FROM needs WHERE id = 1").fetchone()
        if not row:
            return {"energy": 88.0, "focus": 84.0, "mood": 80.0, "caffeine": 25.0, "session_minutes": 0.0}
        return {k: float(row[k]) for k in ("energy", "focus", "mood", "caffeine", "session_minutes")}

    def save_needs(self, energy: float, focus: float, mood: float, caffeine: float, session_minutes: float) -> None:
        clamp = lambda v: max(0.0, min(100.0, round(float(v), 1)))
        self.conn.execute(
            """
            UPDATE needs SET energy = ?, focus = ?, mood = ?, caffeine = ?, session_minutes = ?, updated_at = ?
            WHERE id = 1
            """,
            (clamp(energy), clamp(focus), clamp(mood), clamp(caffeine), max(0.0, round(float(session_minutes), 1)), _utc_now()),
        )
        self.conn.commit()

    def get_room_state(self) -> dict[str, Any]:
        row = self.conn.execute("SELECT * FROM room_state WHERE id = 1").fetchone()
        return dict(row) if row else {"time_of_day": "evening", "weather": "rain", "credits": 0}

    def save_room_state(self, time_of_day: str | None = None, weather: str | None = None) -> None:
        cur = self.get_room_state()
        tod = time_of_day if time_of_day is not None else cur.get("time_of_day", "evening")
        wx = weather if weather is not None else cur.get("weather", "rain")
        self.conn.execute(
            "UPDATE room_state SET time_of_day = ?, weather = ?, updated_at = ? WHERE id = 1",
            (tod, wx, _utc_now()),
        )
        self.conn.commit()

    def set_credits(self, value: int) -> None:
        self.conn.execute(
            "UPDATE room_state SET credits = ?, updated_at = ? WHERE id = 1",
            (max(0, int(value)), _utc_now()),
        )
        self.conn.commit()

    def add_credits(self, delta: int) -> int:
        cur = int(self.get_room_state().get("credits", 0))
        nxt = max(0, cur + int(delta))
        self.set_credits(nxt)
        return nxt

    # --- Catalog index, Practice Stats & Skill Tree ---
    def sync_modules_catalog(self, cards: list[Any]) -> None:
        now = _utc_now()
        self.conn.executemany(
            """
            INSERT INTO modules (module_id, track_id, number, title, kind, language, implemented, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(module_id) DO UPDATE SET
                track_id = excluded.track_id,
                number = excluded.number,
                title = excluded.title,
                kind = excluded.kind,
                language = excluded.language,
                implemented = excluded.implemented,
                updated_at = excluded.updated_at
            """,
            [
                (c.id, c.stage, c.number, c.title, c.kind, c.language, 1 if c.implemented else 0, now)
                for c in cards
            ],
        )
        self.conn.commit()

    def record_practice(self, category: str, difficulty: str, passed: bool, xp_awarded: int) -> None:
        now = _utc_now()
        self.conn.execute(
            "INSERT INTO practice_stats (category, difficulty, passed, xp_awarded, created_at) VALUES (?, ?, ?, ?, ?)",
            (category, difficulty, 1 if passed else 0, xp_awarded, now),
        )
        if passed and xp_awarded > 0:
            self.add_xp(xp_awarded)
            self.add_skill_xp(category, xp_awarded)
        self.conn.commit()

    def get_practice_summary(self) -> dict[str, Any]:
        total = self.conn.execute("SELECT COUNT(*) AS c FROM practice_stats").fetchone()["c"]
        solved = self.conn.execute("SELECT COUNT(*) AS c FROM practice_stats WHERE passed = 1").fetchone()["c"]
        rows = self.conn.execute(
            "SELECT category, SUM(passed) AS solved, COUNT(*) AS attempts FROM practice_stats GROUP BY category"
        ).fetchall()
        return {
            "total": int(total),
            "solved": int(solved),
            "by_category": {r["category"]: {"solved": int(r["solved"] or 0), "attempts": int(r["attempts"])} for r in rows},
        }

    def add_skill_xp(self, skill: str, xp_delta: int) -> None:
        now = _utc_now()
        row = self.conn.execute("SELECT xp FROM skill_tree WHERE skill = ?", (skill,)).fetchone()
        new_xp = (int(row["xp"]) if row else 0) + max(0, int(xp_delta))
        new_level = 1 + new_xp // 200
        self.conn.execute(
            """
            INSERT INTO skill_tree (skill, level, xp, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(skill) DO UPDATE SET
                level = excluded.level,
                xp = excluded.xp,
                updated_at = excluded.updated_at
            """,
            (skill, new_level, new_xp, now),
        )
        self.conn.commit()

    def get_skill_tree(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT skill, level, xp FROM skill_tree ORDER BY xp DESC").fetchall()
        return [dict(r) for r in rows]

    # --- Security Arsenal Progress & Achievements ---
    def record_tool_run(self, tool_id: str, cmd: str, bonus_xp: int = 25, ach_title: str = "") -> tuple[int, bool]:
        """Record tool practice run. Return (delta_xp, unlocked_new_achievement)."""
        now = _utc_now()
        row = self.conn.execute("SELECT runs, completed, xp_awarded FROM tools_progress WHERE tool_id = ?", (tool_id,)).fetchone()
        runs = (int(row["runs"]) if row else 0) + 1
        was_completed = bool(row["completed"]) if row else False
        prev_xp = int(row["xp_awarded"]) if row else 0

        delta_xp = 0
        unlocked_ach = False
        new_completed = 1 if (was_completed or runs >= 1) else 0
        new_xp = prev_xp
        if not was_completed:
            delta_xp = bonus_xp
            new_xp = prev_xp + bonus_xp
            self.add_xp(delta_xp)
            self.add_skill_xp("security_tools", delta_xp)
            ach_id = f"ach_{tool_id}"
            cur_ach = self.conn.execute("SELECT 1 FROM tool_achievements WHERE achievement_id = ?", (ach_id,)).fetchone()
            if not cur_ach:
                self.conn.execute(
                    "INSERT INTO tool_achievements (achievement_id, title, tool_id, unlocked_at) VALUES (?, ?, ?, ?)",
                    (ach_id, ach_title or f"Освоен инструмент: {tool_id}", tool_id, now),
                )
                unlocked_ach = True

        self.conn.execute(
            """
            INSERT INTO tools_progress (tool_id, runs, completed, last_cmd, xp_awarded, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(tool_id) DO UPDATE SET
                runs = excluded.runs,
                completed = excluded.completed,
                last_cmd = excluded.last_cmd,
                xp_awarded = excluded.xp_awarded,
                updated_at = excluded.updated_at
            """,
            (tool_id, runs, new_completed, cmd[:500], new_xp, now),
        )
        self.conn.commit()
        return delta_xp, unlocked_ach

    def get_tools_progress(self) -> dict[str, dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM tools_progress").fetchall()
        return {r["tool_id"]: dict(r) for r in rows}

    def get_tool_achievements(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT achievement_id, title, tool_id, unlocked_at FROM tool_achievements ORDER BY unlocked_at DESC").fetchall()
        return [dict(r) for r in rows]

    # --- Player Meta (reputation, session counter, purchased upgrades) ---
    def get_meta(self, key: str, default: str = "") -> str:
        row = self.conn.execute("SELECT value FROM player_meta WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default

    def set_meta(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO player_meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
        self.conn.commit()

    def get_reputation(self) -> int:
        return int(self.get_meta("reputation", "0") or 0)

    def add_reputation(self, delta: int) -> int:
        val = max(0, self.get_reputation() + delta)
        self.set_meta("reputation", str(val))
        return val

    def add_credits(self, delta: int) -> int:
        self.conn.execute(
            "UPDATE room_state SET credits = MAX(0, credits + ?), updated_at = ? WHERE id = 1",
            (delta, _utc_now()),
        )
        self.conn.commit()
        return int(self.get_room_state().get("credits", 0))

    # --- DFIR Evidence Board & Incident Reports ---
    def save_evidence_board(self, board_id: str, nodes: list[dict[str, Any]], edges: list[dict[str, Any]]) -> None:
        self.conn.execute(
            """
            INSERT INTO evidence_boards (board_id, nodes_json, edges_json, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(board_id) DO UPDATE SET
                nodes_json = excluded.nodes_json,
                edges_json = excluded.edges_json,
                updated_at = excluded.updated_at
            """,
            (board_id, json.dumps(nodes, ensure_ascii=False), json.dumps(edges, ensure_ascii=False), _utc_now()),
        )
        self.conn.commit()

    def load_evidence_board(self, board_id: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        row = self.conn.execute("SELECT nodes_json, edges_json FROM evidence_boards WHERE board_id = ?", (board_id,)).fetchone()
        if not row:
            return [], []
        return json.loads(row["nodes_json"]), json.loads(row["edges_json"])

    def save_incident_report(
        self, board_id: str, entry_point: str, affected_nodes: str, root_cause: str,
        iocs: str, patches: str, recommendations: str, grade: str, score: int,
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO incident_reports (board_id, entry_point, affected_nodes, root_cause, iocs, patches, recommendations, grade, score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (board_id, entry_point, affected_nodes, root_cause, iocs, patches, recommendations, grade, score, _utc_now()),
        )
        self.conn.commit()

    def get_incident_reports(self, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM incident_reports ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    # --- Player Toolkit ---
    def save_toolkit_script(self, script_id: str, name: str, filename: str, description: str, tags: str, code: str) -> int:
        row = self.conn.execute("SELECT version FROM player_toolkit WHERE script_id = ?", (script_id,)).fetchone()
        ver = (int(row["version"]) + 1) if row else 1
        self.conn.execute(
            """
            INSERT INTO player_toolkit (script_id, name, filename, description, tags, code, version, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(script_id) DO UPDATE SET
                name = excluded.name,
                filename = excluded.filename,
                description = excluded.description,
                tags = excluded.tags,
                code = excluded.code,
                version = excluded.version,
                updated_at = excluded.updated_at
            """,
            (script_id, name, filename, description, tags, code, ver, _utc_now()),
        )
        self.conn.commit()
        return ver

    def record_toolkit_use(self, script_id: str, minutes_saved: int = 3) -> None:
        self.conn.execute(
            "UPDATE player_toolkit SET uses_count = uses_count + 1, saved_minutes = saved_minutes + ?, updated_at = ? WHERE script_id = ?",
            (minutes_saved, _utc_now(), script_id),
        )
        self.conn.commit()

    def get_toolkit_scripts(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM player_toolkit ORDER BY updated_at DESC").fetchall()
        return [dict(r) for r in rows]

    # --- Smart Diagnostics & Spaced Repetition ---
    def record_skill_error(self, skill: str, detail: str) -> None:
        now = _utc_now()
        self.conn.execute(
            """
            INSERT INTO error_telemetry (skill, error_count, last_detail, updated_at)
            VALUES (?, 1, ?, ?)
            ON CONFLICT(skill) DO UPDATE SET
                error_count = error_count + 1,
                last_detail = excluded.last_detail,
                updated_at = excluded.updated_at
            """,
            (skill, detail[:300], now),
        )
        session = int(self.get_meta("session_num", "1") or 1)
        self.conn.execute(
            """
            INSERT INTO review_queue (skill, interval_sessions, due_session, mastered, updated_at)
            VALUES (?, 1, ?, 0, ?)
            ON CONFLICT(skill) DO UPDATE SET
                interval_sessions = 1,
                due_session = excluded.due_session,
                mastered = 0,
                updated_at = excluded.updated_at
            """,
            (skill, session + 1, now),
        )
        self.conn.commit()

    def mark_skill_reviewed(self, skill: str) -> None:
        now = _utc_now()
        row = self.conn.execute("SELECT interval_sessions FROM review_queue WHERE skill = ?", (skill,)).fetchone()
        cur_int = int(row["interval_sessions"]) if row else 1
        next_int = 3 if cur_int < 3 else (7 if cur_int < 7 else 14)
        mastered = 1 if next_int >= 14 else 0
        session = int(self.get_meta("session_num", "1") or 1)
        self.conn.execute(
            """
            INSERT INTO review_queue (skill, interval_sessions, due_session, mastered, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(skill) DO UPDATE SET
                interval_sessions = excluded.interval_sessions,
                due_session = excluded.due_session,
                mastered = excluded.mastered,
                updated_at = excluded.updated_at
            """,
            (skill, next_int, session + next_int, mastered, now),
        )
        self.conn.commit()

    def get_weak_spots(self, limit: int = 3) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT skill, error_count, last_detail, updated_at FROM error_telemetry ORDER BY error_count DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_review_queue(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM review_queue ORDER BY mastered ASC, due_session ASC").fetchall()
        return [dict(r) for r in rows]

    # --- Bounty Board ---
    def upsert_bounty(self, b: dict[str, Any]) -> None:
        self.conn.execute(
            """
            INSERT OR IGNORE INTO bounty_contracts
                (contract_id, client, title, story, category, difficulty, reward_cr, reward_rep, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'open', ?)
            """,
            (b["contract_id"], b["client"], b["title"], b["story"], b["category"], b["difficulty"], int(b["reward_cr"]), int(b["reward_rep"]), _utc_now()),
        )
        self.conn.commit()

    def get_bounties(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM bounty_contracts ORDER BY status ASC, created_at DESC").fetchall()
        return [dict(r) for r in rows]

    def complete_bounty(self, contract_id: str) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM bounty_contracts WHERE contract_id = ?", (contract_id,)).fetchone()
        if not row or row["status"] == "completed":
            return None
        self.conn.execute("UPDATE bounty_contracts SET status = 'completed' WHERE contract_id = ?", (contract_id,))
        self.add_credits(int(row["reward_cr"]))
        self.add_reputation(int(row["reward_rep"]))
        self.conn.commit()
        return dict(row)

    def unlock_achievement(self, ach_id: str, title: str, description: str = "", kind: str = "general") -> bool:
        cur = self.conn.execute("SELECT 1 FROM achievements WHERE achievement_id = ?", (ach_id,)).fetchone()
        if cur:
            return False
        self.conn.execute(
            "INSERT INTO achievements (achievement_id, title, description, kind, unlocked_at) VALUES (?, ?, ?, ?, ?)",
            (ach_id, title, description, kind, _utc_now()),
        )
        self.conn.commit()
        return True

    def get_achievements(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM achievements ORDER BY unlocked_at DESC").fetchall()
        return [dict(r) for r in rows]

    # --- Narrative, NPCs, Story Choices, World News & Defense History ---
    def upsert_npc(self, npc_id: str, name: str, role: str, trust: int, mood: str, last_message: str) -> None:
        self.conn.execute(
            """
            INSERT OR IGNORE INTO npc_relations (npc_id, name, role, trust, mood, last_message, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (npc_id, name, role, trust, mood, last_message, _utc_now()),
        )
        self.conn.commit()

    def update_npc_trust(self, npc_id: str, delta: int, message: str = "") -> int:
        row = self.conn.execute("SELECT trust, last_message FROM npc_relations WHERE npc_id = ?", (npc_id,)).fetchone()
        if not row:
            return 50
        new_trust = max(0, min(100, int(row["trust"]) + delta))
        mood = "Высокое доверие" if new_trust >= 75 else ("Дружелюбное" if new_trust >= 55 else ("Настороженное" if new_trust < 35 else "Нейтральное"))
        self.conn.execute(
            "UPDATE npc_relations SET trust = ?, mood = ?, last_message = ?, updated_at = ? WHERE npc_id = ?",
            (new_trust, mood, message or row["last_message"], _utc_now(), npc_id),
        )
        self.conn.commit()
        return new_trust

    def get_npcs(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM npc_relations ORDER BY trust DESC").fetchall()
        return [dict(r) for r in rows]

    def record_story_choice(self, choice_id: str, title: str, decision: str, npc_id: str, trust_delta: int) -> bool:
        cur = self.conn.execute("SELECT 1 FROM story_choices WHERE choice_id = ?", (choice_id,)).fetchone()
        if cur:
            return False
        self.conn.execute(
            "INSERT INTO story_choices (choice_id, title, decision, npc_id, trust_delta, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (choice_id, title, decision, npc_id, trust_delta, _utc_now()),
        )
        self.update_npc_trust(npc_id, trust_delta, f"Принято решение: {decision}")
        self.conn.commit()
        return True

    def get_story_choices(self) -> dict[str, dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM story_choices").fetchall()
        return {r["choice_id"]: dict(r) for r in rows}

    def add_world_news(self, headline: str, body: str, tag: str = "ATX-NEWS") -> None:
        self.conn.execute(
            "INSERT INTO world_news (headline, body, tag, created_at) VALUES (?, ?, ?, ?)",
            (headline, body, tag, _utc_now()),
        )
        self.conn.commit()

    def get_world_news(self, limit: int = 20) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM world_news ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def record_defense_run(self, scenario: str, difficulty: str, uptime_left: float, blocked_waves: int, total_waves: int, won: bool) -> None:
        self.conn.execute(
            "INSERT INTO defense_history (scenario, difficulty, uptime_left, blocked_waves, total_waves, won, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (scenario, difficulty, round(uptime_left, 1), blocked_waves, total_waves, 1 if won else 0, _utc_now()),
        )
        self.conn.commit()

    def get_defense_history(self, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM defense_history ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    # --- Detection (Sigma), STRIDE, OSINT, OPSEC & Kill Chain ---
    def save_sigma_rule(self, rule_id: str, title: str, yaml_text: str, tp: int, fn: int, fp: int, passed: bool) -> None:
        self.conn.execute(
            """
            INSERT INTO sigma_rules (rule_id, title, yaml_text, tp, fn, fp, passed, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(rule_id) DO UPDATE SET
                title = excluded.title, yaml_text = excluded.yaml_text,
                tp = excluded.tp, fn = excluded.fn, fp = excluded.fp,
                passed = excluded.passed, updated_at = excluded.updated_at
            """,
            (rule_id, title, yaml_text, tp, fn, fp, 1 if passed else 0, _utc_now()),
        )
        self.conn.commit()

    def save_stride_node(self, node_id: str, threats: list[str], mitigation: str, score: int) -> None:
        self.conn.execute(
            """
            INSERT INTO stride_models (node_id, threats_json, mitigation, score, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(node_id) DO UPDATE SET
                threats_json = excluded.threats_json, mitigation = excluded.mitigation,
                score = excluded.score, updated_at = excluded.updated_at
            """,
            (node_id, json.dumps(threats, ensure_ascii=False), mitigation, score, _utc_now()),
        )
        self.conn.commit()

    def get_stride_models(self) -> dict[str, dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM stride_models").fetchall()
        return {r["node_id"]: dict(r) for r in rows}

    def save_osint_case(self, case_id: str, verdict: str, iocs: list[str], passed: bool) -> None:
        self.conn.execute(
            """
            INSERT INTO osint_cases (case_id, verdict, iocs_json, passed, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(case_id) DO UPDATE SET
                verdict = excluded.verdict, iocs_json = excluded.iocs_json,
                passed = excluded.passed, updated_at = excluded.updated_at
            """,
            (case_id, verdict, json.dumps(iocs, ensure_ascii=False), 1 if passed else 0, _utc_now()),
        )
        self.conn.commit()

    def record_opsec_event(self, source: str, command: str, noise_score: int, trace_note: str, quiet_tip: str) -> None:
        self.conn.execute(
            "INSERT INTO opsec_events (source, command, noise_score, trace_note, quiet_tip, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (source, command[:250], int(noise_score), trace_note, quiet_tip, _utc_now()),
        )
        self.conn.commit()

    def get_opsec_events(self, limit: int = 30) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM opsec_events ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

    def save_killchain_progress(self, scenario_id: str, stage_idx: int, mode: str, completed: bool) -> None:
        self.conn.execute(
            """
            INSERT INTO killchain_progress (scenario_id, stage_idx, mode, completed, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(scenario_id) DO UPDATE SET
                stage_idx = excluded.stage_idx, mode = excluded.mode,
                completed = excluded.completed, updated_at = excluded.updated_at
            """,
            (scenario_id, stage_idx, mode, 1 if completed else 0, _utc_now()),
        )
        self.conn.commit()

    def get_setting(self, key: str, default: str = "") -> str:
        row = self.conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return str(row["value"]) if row else default

    def set_setting(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO settings (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()
