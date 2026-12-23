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
    ev = [('10.0.0.5',1),('10.0.0.5',2),('10.0.0.5',3),('203.0.113.9',22),('203.0.113.9',80),('203.0.113.9',443)]
    checks.append({'name':'Только внешний сканер','passed': mod.external_scanners(ev,'10.0.0.0/8',3)==['203.0.113.9'], 'message':'Ожидалось [203.0.113.9]'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
