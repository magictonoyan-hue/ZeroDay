#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
f = ws / 'configs.txt'
lines = [l.strip() for l in f.read_text(encoding='utf-8').splitlines() if l.strip()] if f.exists() else []
checks = [{'name': 'configs.txt создан', 'passed': f.exists(), 'message': 'OK' if f.exists() else 'Нет файла'}, {'name': 'Найдены оба .conf файла', 'passed': len(lines) == 2 and all(l.endswith('.conf') for l in lines), 'message': f'Найдено: {lines}'}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
