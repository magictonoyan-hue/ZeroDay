#!/usr/bin/env python3
import json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
df = (ws / 'Dockerfile').read_text(encoding='utf-8')
lines = [l.strip() for l in df.splitlines() if l.strip() and not l.strip().startswith('#')]
checks = []
has_from = any(l.upper().startswith('FROM ') for l in lines)
no_latest = has_from and not any(l.upper().startswith('FROM ') and ':latest' in l.lower() for l in lines)
users = [l.split(None, 1)[1].strip().lower() for l in lines if l.upper().startswith('USER ') and len(l.split()) > 1]
non_root = bool(users) and users[-1] not in ('root', '0')
checks.append({'name': 'FROM без :latest', 'passed': no_latest, 'message': 'Замени :latest на конкретный тег (напр. 3.12-slim)'})
checks.append({'name': 'Non-root USER', 'passed': non_root, 'message': 'Добавь USER appuser'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
