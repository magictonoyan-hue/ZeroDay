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
    checks.append({'name':'Обе проблемы','passed': mod.system_audit(8, 16, ['CAP_SYS_ADMIN'])=={'ok':False,'issues':['OVERFLOW','UNSAFE_CAP']}, 'message':'Проверь условия'})
    checks.append({'name':'Чистый сервис','passed': mod.system_audit(16, 8, ['CAP_NET_BIND_SERVICE'])=={'ok':True,'issues':[]}, 'message':'Ожидался ok=True'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
