#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
spec = importlib.util.spec_from_file_location("sol", ws / "solution.py")
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)
    e1 = mod.parse_line("10.0.0.1 200")
    e2 = mod.parse_line("10.0.0.2 404")
    bad1 = mod.parse_line("broken_line")
    bad2 = mod.parse_line("10.0.0.3 notanumber")
    checks.append({"name": "Парсинг 200 OK", "passed": e1 is not None and e1.ip == "10.0.0.1" and e1.status == 200 and not e1.is_error(), "message": f"{e1}"})
    checks.append({"name": "Парсинг 404 Error", "passed": e2 is not None and e2.is_error(), "message": f"{e2}"})
    checks.append({"name": "Битые строки -> None", "passed": bad1 is None and bad2 is None, "message": f"bad1={bad1}, bad2={bad2}"})
except Exception as e:
    checks.append({"name": "Выполнение кода", "passed": False, "message": f"{type(e).__name__}: {e}"})
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
