#!/usr/bin/env python3
import json, sqlite3, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
sql = (ws / 'solution.sql').read_text(encoding='utf-8').strip()
checks = []
try:
    con = sqlite3.connect(':memory:')
    con.executescript("CREATE TABLE events(ip TEXT, status TEXT); INSERT INTO events VALUES('1.1.1.1','FAIL'),('1.1.1.1','FAIL'),('2.2.2.2','FAIL'),('3.3.3.3','OK'),('3.3.3.3','OK');")
    rows = con.execute(sql).fetchall()
    exp = [('1.1.1.1', 2)]
    checks.append({'name': 'Результат SQL', 'passed': rows == exp, 'message': f'Получено: {rows!r}'})
except Exception as e:
    checks.append({'name': 'Ошибка SQL', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
