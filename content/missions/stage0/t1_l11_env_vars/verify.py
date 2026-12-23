#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
f = ws / 'mode.txt'
t = f.read_text(encoding='utf-8').strip() if f.exists() else ''
checks = [{'name': 'mode.txt == MODE=production', 'passed': t == 'MODE=production', 'message': f'Получено: {t!r}'}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
