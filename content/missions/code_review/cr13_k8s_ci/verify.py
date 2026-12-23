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

    import re
    rb = (ws / 'rbac.yaml').read_text(encoding='utf-8')
    pd = (ws / 'pod.yaml').read_text(encoding='utf-8')
    ci = (ws / 'ci.yml').read_text(encoding='utf-8')
    checks.append({'name': 'RBAC без wildcard *', 'passed': '*' not in rb, 'message':'Убери *'})
    checks.append({'name': 'Pod runAsNonRoot + no priv esc', 'passed': 'runAsNonRoot: true' in pd and 'allowPrivilegeEscalation: false' in pd, 'message':'securityContext'})
    checks.append({'name': 'CI action закреплён по SHA40', 'passed': bool(re.search(r'@[0-9a-fA-F]{40}', ci)), 'message':'Pin SHA40'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
