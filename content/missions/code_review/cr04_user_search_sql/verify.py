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
    db = load('db.py'); sg = load('sort_guard.py'); sv = load('service.py')
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE users(name TEXT, role TEXT)')
    con.executemany('INSERT INTO users VALUES (?,?)', [('alice','admin'),('bob','user')])
    checks.append({'name': 'Поиск alice работает', 'passed': db.find_user(con,'alice')==('alice','admin'), 'message':'alice'})
    checks.append({'name': 'SQLi нейтрализован', 'passed': db.find_user(con, "' OR '1'='1") is None, 'message':'SQLi passed!'})
    bad_col = False
    try: sg.safe_sort('name; DROP TABLE users')
    except ValueError: bad_col = True
    checks.append({'name': 'Allowlist ORDER BY', 'passed': bad_col and sg.safe_sort('name')=='name', 'message':'allowlist'})
    checks.append({'name': 'None -> anonymous', 'passed': sv.user_label(None)=='anonymous', 'message':'None check'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
