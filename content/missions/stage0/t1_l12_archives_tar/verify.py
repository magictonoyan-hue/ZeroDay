#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
import tarfile
f = ws / 'logs_backup.tar.gz'
ok = f.exists() and tarfile.is_tarfile(f)
checks = [{'name': 'Валидный logs_backup.tar.gz', 'passed': ok, 'message': 'OK' if ok else 'Используй tar -czf logs_backup.tar.gz bundle/'}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
