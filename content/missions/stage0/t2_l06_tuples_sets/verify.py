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

    r1 = mod.find_shared_ips(["10.0.0.1", "10.0.0.2", "10.0.0.2"], ["10.0.0.2", "10.0.0.3", "10.0.0.1"])
    checks.append({"name": "Общие уникальные IP", "passed": r1 == ["10.0.0.1", "10.0.0.2"], "message": f"Получено: {r1!r}"})
    r2 = mod.find_shared_ips(["1.1.1.1"], ["2.2.2.2"])
    checks.append({"name": "Нет пересечений", "passed": r2 == [], "message": f"Получено: {r2!r}"})
    if diff == "master":
        r3 = mod.find_shared_ips([], ["10.0.0.1"])
        checks.append({"name": "[MASTER] Пустой список", "passed": r3 == [], "message": f"Получено: {r3!r}"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
