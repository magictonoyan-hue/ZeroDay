#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
import hashlib
f = ws / 'artifact.sha256'
exp = hashlib.sha256((ws / 'artifact.bin').read_bytes()).hexdigest()
t = f.read_text(encoding='utf-8') if f.exists() else ''
checks = [{'name': 'SHA-256 совпадает', 'passed': exp in t, 'message': 'OK' if exp in t else f'Ожидался хэш {exp[:16]}...'}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
