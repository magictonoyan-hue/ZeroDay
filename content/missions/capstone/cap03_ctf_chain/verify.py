#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
lab = Path(__file__).resolve().parent / 'lab'
spec = importlib.util.spec_from_file_location('ctf', ws / 'solve_ctf.py')
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)
    r = mod.solve(str(lab / 'clue.txt'), str(lab / 'vault.db'))
    checks.append({'name': 'FLAG совпал', 'passed': r.get('flag') == 'FLAG{atx_zero_to_master_2026}', 'message': f'got={r}'})
    checks.append({'name': 'SHA-256 совпал', 'passed': r.get('sha256') == 'dedd4c4f1d04f49f8ba4e1c6e884fde7ea07727d8dc44ff96430b2623042b15c', 'message': f'got={r}'})
except Exception as e:
    checks.append({'name': 'Ошибка решения', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
