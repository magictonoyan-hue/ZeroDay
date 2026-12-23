#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
diff = sys.argv[2] if len(sys.argv) > 2 else 'zero'
spec = importlib.util.spec_from_file_location('sol', ws / 'solution.py')
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)
    import hashlib, hmac
    k, m, n = b'secret', b'data', b'1'*12
    sig = hmac.new(k, n+m, hashlib.sha256).hexdigest()
    s = set()
    ok1 = mod.accept_signed_packet(k, m, n, sig, s)
    ok2 = mod.accept_signed_packet(k, m, n, sig, s)
    ok3 = mod.accept_signed_packet(k, m, b'2'*12, 'bad', s)
    checks.append({'name':'Аутентичный пакет + защита от replay','passed': ok1 is True and ok2 is False and ok3 is False and len(s)==1, 'message':'Проверь replay и HMAC'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
