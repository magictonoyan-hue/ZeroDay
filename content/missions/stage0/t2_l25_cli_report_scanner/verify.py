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

    f = [{"severity": "low", "rule": "r1"}, {"severity": "HIGH", "rule": "r2"}, {"severity": "LOW", "rule": "r3"}]
    r = mod.summarize_report(f)
    checks.append({"name": "FAIL при HIGH", "passed": r == {"total": 3, "by_severity": {"LOW": 2, "HIGH": 1}, "status": "FAIL"}, "message": f"Получено: {r!r}"})
    r2 = mod.summarize_report([{"severity": "medium", "rule": "r4"}])
    checks.append({"name": "PASS без HIGH/CRITICAL", "passed": r2 == {"total": 1, "by_severity": {"MEDIUM": 1}, "status": "PASS"}, "message": f"Получено: {r2!r}"})
    if diff == "master":
        r3 = mod.summarize_report([])
        checks.append({"name": "[MASTER] Пустой отчёт -> PASS", "passed": r3 == {"total": 0, "by_severity": {}, "status": "PASS"}, "message": f"Получено: {r3!r}"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
