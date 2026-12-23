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
    con = sqlite3.connect(':memory:')
    con.executescript((ws / 'schema.sql').read_text(encoding='utf-8'))
    idx = [r[1] for r in con.execute('PRAGMA index_list(events)').fetchall()]
    checks.append({'name': 'Индекс idx_events_ip создан', 'passed': 'idx_events_ip' in idx, 'message': f'idx={idx}'})
    pr = load('privacy.py'); st = load('stats.py')
    m = pr.mask_email('alice@example.com')
    checks.append({'name': 'Email замаскирован', 'passed': 'alice' not in m and '@example.com' in m, 'message': f'got={m}'})
    checks.append({'name': 'Уникальные IP', 'passed': st.unique_ips(['1.1.1.1','1.1.1.1','2.2.2.2'])==2, 'message': 'set(ips)'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
