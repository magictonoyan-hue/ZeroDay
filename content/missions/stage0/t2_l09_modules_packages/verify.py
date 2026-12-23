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

    import hashlib
    checks.append({"name": "192.168.1.1 приватный", "passed": mod.is_private_ip("192.168.1.1") is True, "message": "Ожидался True"})
    checks.append({"name": "8.8.8.8 публичный", "passed": mod.is_private_ip("8.8.8.8") is False, "message": "Ожидался False"})
    exp = hashlib.sha256(b"zero-day").hexdigest()
    got = mod.sha256_hex("zero-day")
    checks.append({"name": "SHA-256 корректный", "passed": got == exp, "message": f"Получено: {got!r}"})
    if diff == "master":
        checks.append({"name": "[MASTER] Невалидный IP -> False", "passed": mod.is_private_ip("999.1.1.1") is False, "message": "Ожидался False"})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
