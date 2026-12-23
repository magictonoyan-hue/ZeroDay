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
    checks.append({'name':'12 знаков, 62 символа','passed': abs(mod.password_entropy(12, 62) - 71.45) < 0.02, 'message':'Ожидалось ~71.45'})
    checks.append({'name':'Граничный случай','passed': mod.password_entropy(0, 62)==0.0 and mod.password_entropy(10, 1)==0.0, 'message':'Ожидалось 0.0'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
