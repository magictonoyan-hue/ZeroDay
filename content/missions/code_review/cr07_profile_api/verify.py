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

    ac = load('access.py'); ck = load('cookies.py'); hd = load('headers.py')
    checks.append({'name': 'IDOR закрыт', 'passed': ac.can_view_profile(1,'user',1) is True and ac.can_view_profile(1,'user',2) is False and ac.can_view_profile(9,'admin',2) is True, 'message':'owner check'})
    cs = ck.build_session_cookie('xyz').lower()
    checks.append({'name': 'Cookie flags', 'passed': all(f in cs for f in ('httponly','secure','samesite')), 'message': f'cookie={cs}'})
    hs = {k.lower(): v.lower() for k, v in hd.security_headers().items()}
    checks.append({'name': 'Security headers', 'passed': hs.get('x-content-type-options')=='nosniff', 'message': f'hdrs={hs}'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
