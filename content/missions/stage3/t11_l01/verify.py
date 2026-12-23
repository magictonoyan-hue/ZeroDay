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

    bad = 'FROM python:latest\nCOPY . /app\n'
    good = 'FROM python:3.12-slim\nUSER appuser\n'
    checks.append({'name': 'Находит проблемы', 'passed': mod.audit_dockerfile(bad) == ['LATEST_TAG', 'ROOT_USER'], 'message': 'Ожидались LATEST_TAG и ROOT_USER'})
    checks.append({'name': 'Чистый Dockerfile', 'passed': mod.audit_dockerfile(good) == [], 'message': 'Ожидался пустой список'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
