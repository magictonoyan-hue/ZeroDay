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

    j = load('jwt_check.py'); c = load('claims.py'); k = load('keys.py')
    checks.append({'name': 'Запрет alg=none', 'passed': j.verify_alg('HS256') is True and j.verify_alg('none') is False, 'message':'alg'})
    checks.append({'name': 'Проверка exp и aud', 'passed': c.verify_claims({'exp':200,'aud':'api'},100,'api') is True and c.verify_claims({'exp':50,'aud':'api'},100,'api') is False, 'message':'claims'})
    checks.append({'name': 'Длина секрета >= 32 байт', 'passed': k.secret_ok('a'*32) is True and k.secret_ok('short') is False, 'message':'secret'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
