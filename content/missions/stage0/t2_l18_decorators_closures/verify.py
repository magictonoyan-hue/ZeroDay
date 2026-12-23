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

    @mod.count_calls
    def add(a, b):
        return a + b
    r1 = add(2, 3)
    r2 = add(10, 5)
    checks.append({"name": "Результат и счётчик", "passed": r1 == 5 and r2 == 15 and add.calls == 2, "message": f"calls={add.calls}"})
    if diff == "master":
        checks.append({"name": "[MASTER] wraps сохраняет __name__", "passed": add.__name__ == "add", "message": f"__name__={add.__name__!r}"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
