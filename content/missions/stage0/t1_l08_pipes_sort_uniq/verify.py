#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
f = ws / 'stats.txt'
text = f.read_text(encoding='utf-8') if f.exists() else ''
checks = [{'name': 'stats.txt создан', 'passed': f.exists(), 'message': 'OK' if f.exists() else 'Нет файла'}, {'name': 'login_fail == 3', 'passed': '3' in text and 'login_fail' in text, 'message': text.strip()[:90]}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
