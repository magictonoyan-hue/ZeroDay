#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path
ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
f = ws / 'config_safe.ini'
t = f.read_text(encoding='utf-8') if f.exists() else ''
checks = [{'name': 'SECRET_TOKEN удалён', 'passed': f.exists() and 'SECRET_TOKEN' not in t, 'message': 'OK' if 'SECRET_TOKEN' not in t else 'Остался секрет'}, {'name': 'Заменено на REDACTED (2 раза)', 'passed': t.count('REDACTED') == 2, 'message': f'Вхождений: {t.count("REDACTED")}'}]
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
