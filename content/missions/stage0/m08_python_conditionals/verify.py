#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
spec = importlib.util.spec_from_file_location("sol", ws / "solution.py")
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)
    cases = [(-1, "INVALID"), (101, "INVALID"), (0, "LOW"), (39, "LOW"), (40, "MEDIUM"), (79, "MEDIUM"), (80, "HIGH"), (100, "HIGH")]
    for inp, exp in cases:
        got = mod.classify_risk(inp)
        checks.append({"name": f"score={inp} -> {exp}", "passed": got == exp, "message": f"Получено: {got!r}"})
except Exception as e:
    checks.append({"name": "Выполнение кода", "passed": False, "message": f"{type(e).__name__}: {e}"})
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
