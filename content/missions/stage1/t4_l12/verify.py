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
    import sqlite3
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE accounts(name TEXT, balance INT)')
    con.executemany('INSERT INTO accounts VALUES (?,?)', [('a',100),('b',20)])
    ok = mod.transfer(con, 'a', 'b', 40)
    bad = mod.transfer(con, 'a', 'b', 999)
    bals = dict(con.execute('SELECT name, balance FROM accounts').fetchall())
    checks.append({'name':'Атомарный перевод','passed': ok is True and bad is False and bals=={'a':60,'b':60}, 'message':f'bals={bals!r}'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
