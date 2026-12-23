#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
def load(fname):
    spec = importlib.util.spec_from_file_location(fname.replace('.','_'), ws / fname)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
checks = []
try:

    import sqlite3
    lg = load('ledger.py'); lm = load('limits.py')
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE accounts(name TEXT, balance INT)')
    con.executemany('INSERT INTO accounts VALUES (?,?)', [('a',100),('b',50)])
    checks.append({'name': 'Отрицательный перевод отклонён', 'passed': lg.transfer(con,'a','b',-20) is False, 'message':'neg'})
    checks.append({'name': 'Овердрафт отклонён', 'passed': lg.transfer(con,'a','b',500) is False, 'message':'overdraft'})
    checks.append({'name': 'Корректный перевод', 'passed': lg.transfer(con,'a','b',40) is True, 'message':'valid'})
    checks.append({'name': 'Дневной лимит учитывает spent', 'passed': lm.within_daily_limit(300, 800, 1000) is False and lm.within_daily_limit(200, 800, 1000) is True, 'message':'limit'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
