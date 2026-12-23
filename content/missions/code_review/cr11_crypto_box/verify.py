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

    h = load('hashes.py'); n = load('nonces.py'); m = load('mac.py')
    checks.append({'name': 'MD5/SHA1 запрещены', 'passed': h.allow_hash('sha256') is True and h.allow_hash('md5') is False, 'message':'hash'})
    checks.append({'name': 'Повтор nonce пойман', 'passed': n.unique_nonces(['a','b']) is True and n.unique_nonces(['a','a']) is False, 'message':'nonce'})
    checks.append({'name': 'hmac.compare_digest используется', 'passed': 'compare_digest' in (ws / 'mac.py').read_text(encoding='utf-8') and m.eq_tag('x','x') is True and m.eq_tag('x','y') is False, 'message':'timing'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
