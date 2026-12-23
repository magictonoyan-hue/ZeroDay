"""Execution engine: runs player code, invokes verify.py, optional Docker detection."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from app.core.models import Mission, VerifyCheck, VerifyResult


def docker_available() -> bool:
    return shutil.which("docker") is not None


class LabRunner:
    def __init__(self, timeout_sec: int = 12) -> None:
        self.timeout_sec = timeout_sec

    def run_code(self, mission: Mission, workspace: Path, code: str) -> tuple[int, str, str]:
        """Write current code into workspace target file and execute it."""
        target = workspace / mission.target_file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(code, encoding="utf-8")

        lang = mission.language.lower()
        if lang == "bash":
            cmd = ["bash", str(target)]
        elif lang == "python":
            cmd = [sys.executable, str(target)]
        elif lang == "c":
            binary = workspace / "a.out"
            comp = subprocess.run(
                ["gcc", str(target), "-o", str(binary)],
                cwd=str(workspace),
                capture_output=True,
                text=True,
                timeout=self.timeout_sec,
            )
            if comp.returncode != 0:
                return comp.returncode, comp.stdout, comp.stderr
            cmd = [str(binary)]
        else:
            cmd = [sys.executable, str(target)]

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["TERM"] = "xterm"

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(workspace),
                capture_output=True,
                text=True,
                timeout=self.timeout_sec,
                env=env,
            )
            return proc.returncode, proc.stdout, proc.stderr
        except subprocess.TimeoutExpired:
            return -1, "", f"TimeoutError: Превышен лимит времени ({self.timeout_sec} сек). Возможно, бесконечный цикл."
        except FileNotFoundError as exc:
            return -1, "", f"FileNotFoundError: Не найден интерпретатор/компилятор: {exc}"

    def verify(self, mission: Mission, workspace: Path, code: str, difficulty: str) -> VerifyResult:
        """Save player code and execute mission verify.py returning structured VerifyResult."""
        if mission.target_file and code is not None:
            target = workspace / mission.target_file
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(code, encoding="utf-8")

        if not mission.verify_script or not mission.verify_script.exists():
            return VerifyResult(
                passed=False,
                score=0,
                max_score=1,
                checks=[VerifyCheck("verify.py", False, "Файл проверки verify.py не найден.")],
                raw_error="MissingVerifyScript",
            )

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["ZDP_DIFFICULTY"] = difficulty
        env["ZDP_WORKSPACE"] = str(workspace)
        env["ZDP_MISSION_ID"] = mission.id

        try:
            proc = subprocess.run(
                [sys.executable, str(mission.verify_script), str(workspace), difficulty],
                cwd=str(workspace),
                capture_output=True,
                text=True,
                timeout=self.timeout_sec,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return VerifyResult(
                passed=False,
                score=0,
                max_score=1,
                checks=[VerifyCheck("Таймаут", False, f"Проверка превысила {self.timeout_sec} сек.")],
                stderr="TimeoutError: Превышено время проверки.",
                raw_error="TimeoutError",
            )

        raw_out = proc.stdout.strip()
        raw_err = proc.stderr.strip()

        # Parse JSON result emitted on the last non-empty JSON line by verify.py
        parsed = None
        for line in reversed(raw_out.splitlines()):
            line = line.strip()
            if line.startswith("{") and line.endswith("}"):
                try:
                    parsed = json.loads(line)
                    break
                except json.JSONDecodeError:
                    continue

        if parsed is None:
            return VerifyResult(
                passed=False,
                score=0,
                max_score=1,
                checks=[VerifyCheck("Выполнение тестов", False, raw_err or raw_out or "Неверный формат ответа verify.py")],
                stdout=raw_out,
                stderr=raw_err,
                raw_error=raw_err or "VerifyFormatError",
            )

        checks = [
            VerifyCheck(
                name=str(c.get("name", "Тест")),
                passed=bool(c.get("passed", False)),
                message=str(c.get("message", "")),
            )
            for c in parsed.get("checks", [])
        ]
        score = int(parsed.get("score", sum(1 for c in checks if c.passed)))
        max_score = int(parsed.get("max_score", max(len(checks), 1)))
        passed = bool(parsed.get("passed", proc.returncode == 0 and score == max_score))
        return VerifyResult(
            passed=passed,
            score=score,
            max_score=max_score,
            checks=checks,
            stdout=raw_out,
            stderr=raw_err,
            raw_error=raw_err or str(parsed.get("error", "")),
        )
