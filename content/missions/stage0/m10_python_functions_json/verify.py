#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
spec = importlib.util.spec_from_file_location("sol", ws / "solution.py")
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)
    res = mod.build_report(str(ws / "events.txt"), str(ws / "report.json"))
    expected = {"INFO": 2, "WARN": 1, "ERROR": 2}
    checks.append({"name": "Возвращаемый словарь", "passed": res == expected, "message": f"Получено: {res}"})
    out_f = ws / "report.json"
    saved = json.loads(out_f.read_text(encoding="utf-8")) if out_f.exists() else None
    checks.append({"name": "Валидный report.json", "passed": saved == expected, "message": f"В файле: {saved}"})
except Exception as e:
    checks.append({"name": "Выполнение кода", "passed": False, "message": f"{type(e).__name__}: {e}"})
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
