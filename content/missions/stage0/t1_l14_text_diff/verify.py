#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
f = ws / 'changes.diff'
t = f.read_text(encoding='utf-8') if f.exists() else ''
checks = [{'name': 'diff содержит изменение tls', 'passed': 'tls=1.3' in t and 'tls=1.2' in t, 'message': 'OK' if 'tls=1.2' in t else 'Проверь diff -u'}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
