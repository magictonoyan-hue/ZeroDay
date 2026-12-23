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

    data = "user,role,active\nalice,admin,1\nbob,admin,0\ncarol,user,0\ndave,admin,0\n"
    r = mod.find_inactive_admins(data)
    checks.append({"name": "Неактивные админы", "passed": r == ["bob", "dave"], "message": f"Получено: {r!r}"})
    if diff == "master":
        d2 = "user,role,active\n eve , ADMIN , 0 \n"
        checks.append({"name": "[MASTER] Пробелы и регистр", "passed": mod.find_inactive_admins(d2) == ["eve"], "message": "Ожидалось ['eve']"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
