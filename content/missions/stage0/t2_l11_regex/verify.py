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

    txt = "src=10.0.0.5 dst=192.168.1.10 bad=999.1.1.1 repeat=10.0.0.5 ok=8.8.8.8"
    r = mod.extract_ipv4(txt)
    checks.append({"name": "Валидные уникальные IPv4", "passed": r == ["10.0.0.5", "192.168.1.10", "8.8.8.8"], "message": f"Получено: {r!r}"})
    if diff == "master":
        r2 = mod.extract_ipv4("256.0.0.1 1.2.3.255 0.0.0.0")
        checks.append({"name": "[MASTER] Граница 0..255", "passed": r2 == ["1.2.3.255", "0.0.0.0"], "message": f"Получено: {r2!r}"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
