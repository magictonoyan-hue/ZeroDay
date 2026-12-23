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

    f = load('fetcher.py'); st = load('storage.py'); up = load('uploads.py')
    checks.append({'name': 'SSRF allowlist', 'passed': f.allow_url('https://cdn.lab/a.png', {'cdn.lab'}) is True and f.allow_url('http://169.254.169.254/x', {'cdn.lab'}) is False, 'message':'ssrf'})
    checks.append({'name': 'Path Traversal защита', 'passed': st.safe_join('/tmp/up','a.png') is True and st.safe_join('/tmp/up','../../etc/passwd') is False, 'message':'traversal'})
    checks.append({'name': 'Расширения файлов', 'passed': up.allow_ext('pic.png') is True and up.allow_ext('run.sh') is False, 'message':'ext'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
