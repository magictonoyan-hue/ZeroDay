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

    p = load('parser.py')
    a = load('alerts.py')
    r = load('redactor.py')
    ev = p.parse_events(['user=alice status=OK token=SECRET123', 'garbage line'])
    checks.append({'name': 'Нет KeyError на мусорной строке', 'passed': len(ev)==2 and ev[0]['user']=='alice' and ev[1]['user']=='unknown', 'message': f'got={ev}'})
    checks.append({'name': 'Порог bruteforce >= 5', 'passed': a.is_bruteforce(5, 5) is True and a.is_bruteforce(4, 5) is False, 'message': 'off-by-one'})
    msg = r.format_event({'user':'alice','status':'OK','token':'SECRET123'})
    checks.append({'name': 'Токен замаскирован', 'passed': 'SECRET123' not in msg and 'alice' in msg, 'message': f'got={msg}'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
