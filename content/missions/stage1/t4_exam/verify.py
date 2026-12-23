#!/usr/bin/env python3
import json, sqlite3, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
sql = (ws / 'solution.sql').read_text(encoding='utf-8').strip()
checks = []
try:
    con = sqlite3.connect(':memory:')
    con.executescript("CREATE TABLE users(id INT, name TEXT); CREATE TABLE logins(user_id INT, ok INT); INSERT INTO users VALUES(1,'alice'),(2,'bob'),(3,'carol'); INSERT INTO logins VALUES(1,0),(1,0),(2,0),(3,0),(3,0),(3,0),(2,1);")
    rows = con.execute(sql).fetchall()
    exp = [('carol', 3), ('alice', 2)]
    checks.append({'name': 'Результат SQL', 'passed': rows == exp, 'message': f'Получено: {rows!r}'})
except Exception as e:
    checks.append({'name': 'Ошибка SQL', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
