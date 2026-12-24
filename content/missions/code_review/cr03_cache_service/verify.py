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

    import time
    c = load('cache.py'); d = load('dedupe.py'); t = load('ttl.py')
    r1 = c.add_tag('a'); r2 = c.add_tag('b')
    checks.append({'name': 'Изоляция mutable default', 'passed': r1==['a'] and r2==['b'], 'message': f'r1={r1}, r2={r2}'})
    big = [str(i % 5000) for i in range(10000)]
    t0 = time.perf_counter(); rd = d.find_dupes(big); dt = time.perf_counter() - t0
    checks.append({'name': 'O(n) поиск дубликатов (<0.05s)', 'passed': len(rd)==5000 and dt < 0.05, 'message': f'dt={dt:.3f}s (должно быть <0.05s)'})
    checks.append({'name': 'Граница TTL', 'passed': t.is_expired(10, 10) is False and t.is_expired(11, 10) is True, 'message': 'age > ttl'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
