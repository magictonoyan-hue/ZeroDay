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
    db = load('db.py'); wb = load('web.py'); au = load('auth.py'); nt = load('net.py')
    df = (ws / 'Dockerfile').read_text(encoding='utf-8').lower()
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE users(name TEXT, role TEXT)')
    con.execute("INSERT INTO users VALUES ('alice','admin')")
    checks.append({'name': '1. SQLi закрыт', 'passed': db.role_of(con, "' OR '1'='1") is None and db.role_of(con,'alice')==('admin',), 'message':'SQLi'})
    checks.append({'name': '2. XSS экранирован', 'passed': '<script>' not in wb.badge('<script>'), 'message':'XSS'})
    checks.append({'name': '3. IDOR + compare_digest', 'passed': au.can_edit(1,2,'t','t') is False and au.can_edit(1,1,'t','t') is True and 'compare_digest' in (ws / 'auth.py').read_text(encoding='utf-8'), 'message':'auth'})
    checks.append({'name': '4. SSRF allowlist', 'passed': nt.can_fetch('api.lab',{'api.lab'}) is True and nt.can_fetch('169.254.169.254',{'169.254.169.254'}) is False, 'message':'SSRF'})
    checks.append({'name': '5. Dockerfile hardened', 'passed': ':latest' not in df and 'user ' in df and 'user root' not in df, 'message':'Dockerfile'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
