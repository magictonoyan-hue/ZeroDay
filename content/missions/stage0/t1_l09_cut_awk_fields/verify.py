#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
f = ws / 'ips.txt'
lines = [l.strip() for l in f.read_text(encoding='utf-8').splitlines() if l.strip()] if f.exists() else []
checks = [{'name': 'Извлечены ровно 3 IP', 'passed': lines == ['10.0.0.1', '10.0.0.2', '10.0.0.3'], 'message': f'Получено: {lines}'}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
