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
    g = {'A':['B','C'],'B':['D'],'C':['E'],'E':['D'],'D':[]}
    checks.append({'name':'Кратчайший путь = 2','passed': mod.shortest_hops(g,'A','D')==2 and mod.shortest_hops(g,'A','A')==0, 'message':'Проверь dist'})
    checks.append({'name':'Нет пути = -1','passed': mod.shortest_hops(g,'D','A')==-1, 'message':'Ожидалось -1'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
