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

    e1 = mod.IncidentEvent("web-1", "high", "SQLi probe")
    e2 = mod.IncidentEvent("web-1", "LOW", "404")
    checks.append({"name": "is_high() работает", "passed": e1.is_high() is True and e2.is_high() is False, "message": "Проверь логику is_high"})
    if diff == "master":
        immut = False
        try:
            e1.host = "other"
        except Exception:
            immut = True
        checks.append({"name": "[MASTER] frozen=True", "passed": immut, "message": "Ожидался frozen=True dataclass"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
