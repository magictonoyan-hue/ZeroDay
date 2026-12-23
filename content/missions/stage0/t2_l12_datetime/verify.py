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

    checks.append({"name": "Истёкшая сессия", "passed": mod.is_session_expired("2026-01-01T10:00:00", "2026-01-01T10:06:00", 300) is True, "message": "Ожидался True"})
    checks.append({"name": "Живая сессия", "passed": mod.is_session_expired("2026-01-01T10:00:00", "2026-01-01T10:04:00", 300) is False, "message": "Ожидался False"})
    if diff == "master":
        checks.append({"name": "[MASTER] Граница ровно TTL -> False", "passed": mod.is_session_expired("2026-01-01T10:00:00", "2026-01-01T10:05:00", 300) is False, "message": "Ожидался False"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
