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

    s = mod.sign_hmac(b'secret', b'payload')
    checks.append({'name': 'Валидная подпись', 'passed': len(s) == 64 and mod.verify_hmac(b'secret', b'payload', s) is True, 'message': 'Ошибка проверки подписи'})
    checks.append({'name': 'Подменённые данные', 'passed': mod.verify_hmac(b'secret', b'tampered', s) is False, 'message': 'Подпись должна отклониться'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
