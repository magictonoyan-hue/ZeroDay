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

    rn = load('render.py'); lk = load('links.py'); cs = load('csrf.py')
    checks.append({'name': 'XSS экранирован', 'passed': '<script>' not in rn.render_text('<script>alert(1)</script>') and '&lt;script&gt;' in rn.render_text('<script>alert(1)</script>'), 'message':'html.escape'})
    checks.append({'name': 'javascript: URL запрещён', 'passed': lk.safe_link('https://a.test') is True and lk.safe_link('javascript:alert(1)') is False, 'message':'scheme'})
    checks.append({'name': 'CSRF проверка', 'passed': cs.check_csrf('tok','tok') is True and cs.check_csrf('','') is False and cs.check_csrf('tok','bad') is False, 'message':'csrf'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
