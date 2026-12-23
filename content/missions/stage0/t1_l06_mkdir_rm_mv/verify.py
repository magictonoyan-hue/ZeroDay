#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
archive = ws / 'vault' / 'logs' / 'archive.log'
checks = [{'name': 'vault/logs/archive.log существует', 'passed': archive.exists(), 'message': 'OK' if archive.exists() else 'Перемести raw.log'}, {'name': 'raw.log перемещён (удалён из корня)', 'passed': not (ws / 'raw.log').exists(), 'message': 'OK' if not (ws / 'raw.log').exists() else 'Используй mv вместо cp'}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
