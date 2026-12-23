#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
def load(fname):
    spec = importlib.util.spec_from_file_location(fname.replace('.','_'), ws / fname)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
checks = []
try:

    c = load('config.py'); s = load('secrets_cfg.py'); n = load('network_cfg.py')
    checks.append({'name': 'parse_value безопасно парсит числа/списки', 'passed': c.parse_value('[1, 2, 3]')==[1,2,3], 'message': 'literal_eval'})
    eval_blocked = False
    try: c.parse_value("__import__('os').system('echo bad')")
    except Exception: eval_blocked = True
    checks.append({'name': 'eval() заблокирован', 'passed': eval_blocked, 'message': 'Нельзя использовать eval'})
    missing_raised = False
    try: s.get_api_key({})
    except ValueError: missing_raised = True
    checks.append({'name': 'Нет hardcoded secret', 'passed': missing_raised and s.get_api_key({'API_KEY':'ok'})=='ok', 'message': 'Ожидался ValueError'})
    checks.append({'name': 'Валидация порта 1..65535', 'passed': n.validate_port(443) is True and n.validate_port(99999) is False and n.validate_port(0) is False, 'message': 'Проверь границы'})
except Exception as e:
    checks.append({'name': 'Выполнение тестов', 'passed': False, 'message': f'{type(e).__name__}: {e}'})
passed = all(c['passed'] for c in checks)
print(json.dumps({'passed': passed, 'score': sum(c['passed'] for c in checks), 'max_score': len(checks), 'checks': checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
