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

    ev = []
    with mod.AuditScope(ev, "scan"):
        ev.append("WORK")
    checks.append({"name": "Обычный вход/выход", "passed": ev == ["ENTER:scan", "WORK", "EXIT:scan"], "message": f"Получено: {ev!r}"})
    ev2 = []
    raised = False
    try:
        with mod.AuditScope(ev2, "boom"):
            raise RuntimeError("fail")
    except RuntimeError:
        raised = True
    checks.append({"name": "EXIT при исключении", "passed": raised and ev2 == ["ENTER:boom", "EXIT:boom"], "message": f"raised={raised}, ev2={ev2!r}"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
