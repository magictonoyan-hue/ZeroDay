#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
lk = ws / 'current.cfg'
checks = [{'name': 'current.cfg является symlink', 'passed': lk.is_symlink(), 'message': 'OK' if lk.is_symlink() else 'Используй ln -sf real_config.cfg current.cfg'}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
