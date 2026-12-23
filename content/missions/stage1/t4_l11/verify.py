#!/usr/bin/env python3
import json, sqlite3, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
sql = (ws / 'solution.sql').read_text(encoding='utf-8').strip()
checks = []
try:
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE events(ip TEXT, ts TEXT)')
    con.executescript(sql)
    idx = [r[1] for r in con.execute('PRAGMA index_list(events)').fetchall()]
    checks.append({'name': 'Индекс idx_events_ip создан', 'passed': 'idx_events_ip' in idx, 'message': f'Индексы: {idx!r}'})
except Exception as e:
    checks.append({'name': 'Ошибка SQL', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
