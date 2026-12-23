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

    checks.append({'name': 'Внутри подсети', 'passed': mod.ip_in_cidr('10.0.5.42', '10.0.0.0/16') is True, 'message': 'Ожидался True'})
    checks.append({'name': 'Вне подсети', 'passed': mod.ip_in_cidr('192.168.1.1', '10.0.0.0/8') is False, 'message': 'Ожидался False'})
    if diff == 'master':
        checks.append({'name': '[MASTER] Невалидный IP -> False', 'passed': mod.ip_in_cidr('bad-ip', '10.0.0.0/8') is False, 'message': 'Ожидался False'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
