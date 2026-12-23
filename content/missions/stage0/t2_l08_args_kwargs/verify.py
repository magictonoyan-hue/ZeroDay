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

    r1 = mod.format_alert("warn", "ssh", "brute", host="srv1", attempts=9)
    checks.append({"name": "Полный алерт", "passed": r1 == "[WARN] ssh,brute | attempts=9 host=srv1", "message": f"Получено: {r1!r}"})
    r2 = mod.format_alert("info")
    checks.append({"name": "Без тегов и meta", "passed": r2 == "[INFO] none", "message": f"Получено: {r2!r}"})
    if diff == "master":
        r3 = mod.format_alert("error", "api", z=1, a=2)
        checks.append({"name": "[MASTER] Сортировка kwargs", "passed": r3 == "[ERROR] api | a=2 z=1", "message": f"Получено: {r3!r}"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
