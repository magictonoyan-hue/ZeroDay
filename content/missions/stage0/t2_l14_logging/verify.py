#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
diff = sys.argv[2] if len(sys.argv) > 2 else 'zero'
spec = importlib.util.spec_from_file_location('sol', ws / 'solution.py')
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)

    recs = [("debug", "x=1"), ("INFO", "started"), ("WARNING", "high cpu"), ("error", "db down")]
    r = mod.filter_by_level(recs, "WARNING")
    checks.append({"name": "Фильтр WARNING+", "passed": r == ["[WARNING] high cpu", "[ERROR] db down"], "message": f"Получено: {r!r}"})
    if diff == "master":
        r2 = mod.filter_by_level([("UNKNOWN", "junk"), ("CRITICAL", "panic")], "INFO")
        checks.append({"name": "[MASTER] Неизвестный уровень игнорируется", "passed": r2 == ["[CRITICAL] panic"], "message": f"Получено: {r2!r}"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
