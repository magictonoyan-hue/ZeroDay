#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
lab = Path(__file__).resolve().parent / 'lab'
spec = importlib.util.spec_from_file_location('an', ws / 'analyze.py')
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)
    r = mod.analyze_incident(str(lab / 'traffic.pcap'), str(lab / 'access.log'))
    checks.append({'name': 'pcap_packets == 6', 'passed': r.get('pcap_packets') == 6, 'message': f'got={r}'})
    checks.append({'name': 'top_ip == 198.51.100.77', 'passed': r.get('top_ip') == '198.51.100.77', 'message': f'got={r}'})
    checks.append({'name': 'http_401_count == 5', 'passed': r.get('http_401_count') == 5, 'message': f'got={r}'})
except Exception as e:
    checks.append({'name': 'Ошибка анализа', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
