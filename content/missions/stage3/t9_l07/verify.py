#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
diff = sys.argv[2] if len(sys.argv) > 2 else 'zero'
spec = importlib.util.spec_from_file_location('sol', ws / 'solution.py')
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)

    checks.append({'name': 'ELF / PE / SCRIPT', 'passed': mod.detect_binary_format(b'\x7fELF\x02') == 'ELF' and mod.detect_binary_format(b'MZ\x90') == 'PE' and mod.detect_binary_format(b'#!/bin/sh') == 'SCRIPT', 'message': 'Проверь магические байты'})
    checks.append({'name': 'UNKNOWN', 'passed': mod.detect_binary_format(b'\x00\x01') == 'UNKNOWN', 'message': 'Ожидалось UNKNOWN'})
except Exception as e:
    checks.append({'name': 'Выполнение кода', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
