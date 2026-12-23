#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
spec = importlib.util.spec_from_file_location('sol', ws / 'solution.py')
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)
    import base64, json
    t_bad = base64.urlsafe_b64encode(json.dumps({'alg':'none'}).encode()).decode().rstrip('=') + '.abc.sig'
    t_ok = base64.urlsafe_b64encode(json.dumps({'alg':'RS256'}).encode()).decode().rstrip('=') + '.abc.sig'
    checks.append({'name':'JWT header audit','passed': mod.audit_jwt_header(t_bad)=={'alg':'none','safe':False} and mod.audit_jwt_header(t_ok)=={'alg':'RS256','safe':True}, 'message':'Проверь Base64URL'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
