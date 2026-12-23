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
    checks.append({'name':'Дубликаты и вставка','passed': mod.lower_bound([1,2,2,2,5], 2)==1 and mod.lower_bound([1,3,5], 4)==2, 'message':'Проверь левую границу'})
    checks.append({'name':'Больше максимума','passed': mod.lower_bound([1,3,5], 9)==3 and mod.lower_bound([], 5)==0, 'message':'Ожидалось len(arr)'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
