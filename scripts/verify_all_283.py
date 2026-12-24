#!/usr/bin/env python3
"""Verify ALL 283 missions: workspace creation + verify.py runs cleanly on starter/empty state."""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from app.core.mission_loader import MissionLoader
from app.core.runner import LabRunner


def main() -> int:
    ml = MissionLoader()
    runner = LabRunner()
    stages = [s for t in ml.tiers for s in t.stages]
    mods = [m for s in stages for m in s.modules]

    broken: list[tuple[str, str]] = []
    passed_starter: list[str] = []
    ok_count = 0

    for card in mods:
        m = ml.load_mission(card.id)
        if m is None:
            broken.append((card.id, "load_mission returned None"))
            continue
        try:
            with tempfile.TemporaryDirectory() as td:
                ws = ml.prepare_workspace(m, Path(td) / m.id)
                if not ws.exists():
                    broken.append((card.id, "workspace not created"))
                    continue
                code = ""
                if m.target_file and (ws / m.target_file).exists():
                    code = (ws / m.target_file).read_text(encoding="utf-8", errors="replace")
                res = runner.verify(m, ws, code or m.starter_code or "", "zero")
                # Must not throw or produce Python Traceback inside verify error message
                raw_out = " ".join(
                    [
                        res.stdout or "",
                        res.stderr or "",
                        res.raw_error or "",
                        " ".join(getattr(c, "message", "") for c in (res.checks or [])),
                    ]
                )
                if "Traceback (most recent call last)" in raw_out or (res.raw_error or "").strip():
                    broken.append((card.id, f"verify error: {(res.raw_error or raw_out)[:160]}"))
                    continue
                if res.passed:
                    passed_starter.append(card.id)
                ok_count += 1
        except Exception as exc:
            broken.append((card.id, f"{type(exc).__name__}: {exc}"))

    print(f"VERIFIED: {ok_count}/{len(mods)} ran cleanly | broken={len(broken)} | starter_auto_pass={len(passed_starter)}")
    if passed_starter:
        print(f"  NOTE starter_auto_pass (reviewable): {passed_starter[:15]}")
    for mid, err in broken[:20]:
        print(f"  [BROKEN] {mid}: {err}")
    return 1 if broken else 0


if __name__ == "__main__":
    raise SystemExit(main())
