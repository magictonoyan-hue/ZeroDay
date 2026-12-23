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

    r1 = mod.parse_api_response(200, '{"user": "neo"}')
    checks.append({"name": "200 + валидный JSON", "passed": r1 == {"ok": True, "user": "neo"}, "message": f"Получено: {r1!r}"})
    r2 = mod.parse_api_response(404, '{"user": "neo"}')
    checks.append({"name": "404 ошибка", "passed": r2 == {"ok": False, "code": 404}, "message": f"Получено: {r2!r}"})
    if diff == "master":
        r3 = mod.parse_api_response(200, "not-json")
        checks.append({"name": "[MASTER] Битый JSON -> ok:False", "passed": r3 == {"ok": False, "code": 200}, "message": f"Получено: {r3!r}"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
