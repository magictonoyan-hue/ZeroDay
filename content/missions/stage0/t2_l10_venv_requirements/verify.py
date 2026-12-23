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

    sample = "# comment\nPyYAML==6.0.3\n\nrequests>=2.31\nflask\n"
    r = mod.parse_requirements(sample)
    checks.append({"name": "Парсинг пакетов", "passed": r == {"pyyaml": "==6.0.3", "requests": ">=2.31", "flask": ""}, "message": f"Получено: {r!r}"})
    if diff == "master":
        r2 = mod.parse_requirements("pytest~=8.2 # inline comment\n")
        checks.append({"name": "[MASTER] Inline комментарий и ~=", "passed": r2 == {"pytest": "~=8.2"}, "message": f"Получено: {r2!r}"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
