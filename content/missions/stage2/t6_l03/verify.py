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
    rt = [('0.0.0.0/0','gw_inet'),('10.0.0.0/8','gw_corp'),('10.0.5.0/24','gw_lab')]
    checks.append({'name':'LPM -> gw_lab','passed': mod.lookup_route('10.0.5.9', rt)=='gw_lab' and mod.lookup_route('8.8.8.8', rt)=='gw_inet', 'message':'Неверный маршрут'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
