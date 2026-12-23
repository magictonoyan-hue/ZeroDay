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
    pk = [{'src':'1.1.1.1'},{'src':'2.2.2.2'},{'src':'1.1.1.1'},{'src':'3.3.3.3'},{'src':'1.1.1.1'},{'src':'2.2.2.2'}]
    checks.append({'name':'Top 2 talkers','passed': mod.top_talkers(pk, 2)==[('1.1.1.1',3),('2.2.2.2',2)], 'message':'Неверный топ'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
