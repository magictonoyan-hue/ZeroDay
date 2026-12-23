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

    import time
    r = mod.find_duplicates(["a", "b", "a", "c", "b", "b"])
    checks.append({"name": "Дубликаты", "passed": r == ["a", "b"], "message": f"Получено: {r!r}"})
    if diff == "master":
        big = [f"ip-{i % 50000}" for i in range(100000)]
        t0 = time.perf_counter()
        rb = mod.find_duplicates(big)
        dt = time.perf_counter() - t0
        checks.append({"name": "[MASTER] 100k < 0.2s", "passed": len(rb) == 50000 and dt < 0.2, "message": f"dt={dt:.3f}s"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
