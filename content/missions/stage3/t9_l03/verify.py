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

    checks.append({'name': 'Однородные байты = 0', 'passed': abs(mod.shannon_entropy(b'aaaa') - 0.0) < 1e-6, 'message': 'Ожидалось 0.0'})
    checks.append({'name': 'Равномерные 2 символа = 1.0', 'passed': abs(mod.shannon_entropy(b'ab' * 10) - 1.0) < 1e-6, 'message': 'Ожидалось 1.0'})
    if diff == 'master':
        checks.append({'name': '[MASTER] Пустые байты = 0.0', 'passed': mod.shannon_entropy(b'') == 0.0, 'message': 'Ожидалось 0.0'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
