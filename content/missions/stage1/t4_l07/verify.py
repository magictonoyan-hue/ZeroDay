#!/usr/bin/env python3
import json, sqlite3, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
sql = (ws / 'solution.sql').read_text(encoding='utf-8').strip()
checks = []
try:
    con = sqlite3.connect(':memory:')
    con.executescript(sql)
    con.execute("INSERT INTO users (id, email, role) VALUES (1, 'a@b.c', 'user')")
    dup_failed = False
    try:
        con.execute("INSERT INTO users (id, email, role) VALUES (2, 'a@b.c', 'user')")
    except sqlite3.IntegrityError:
        dup_failed = True
    checks.append({'name': 'Таблица и UNIQUE email', 'passed': dup_failed, 'message': 'Ожидалась ошибка UNIQUE на дубликате email'})
except Exception as e:
    checks.append({'name': 'Ошибка SQL', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
