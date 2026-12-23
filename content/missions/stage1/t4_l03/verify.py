#!/usr/bin/env python3
import json, sqlite3, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
sql = (ws / 'solution.sql').read_text(encoding='utf-8').strip()
checks = []
try:
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE users (username TEXT, role TEXT, active INTEGER)')
    con.executemany('INSERT INTO users VALUES (?, ?, ?)', [
        ('alice', 'admin', 1),
        ('bob', 'admin', 0),
        ('carol', 'user', 1),
        ('dave', 'admin', 1),
    ])
    rows = [r[0] for r in con.execute(sql).fetchall()]
    checks.append({'name': 'Результат SQL-запроса', 'passed': rows == ['alice', 'dave'], 'message': f'Получено: {rows!r}'})
except Exception as e:
    checks.append({'name': 'Выполнение SQL', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
