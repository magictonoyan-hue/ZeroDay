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

    checks.append({'name': 'gcd(48, 18)==6', 'passed': mod.gcd(48, 18) == 6, 'message': 'Ожидалось 6'})
    checks.append({'name': 'is_prime(17)/is_prime(15)', 'passed': mod.is_prime(17) is True and mod.is_prime(15) is False, 'message': 'Ошибка проверки простоты'})
    if diff == 'master':
        checks.append({'name': '[MASTER] is_prime(1)==False', 'passed': mod.is_prime(1) is False and mod.is_prime(2) is True, 'message': 'Граничный случай 1 и 2'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
