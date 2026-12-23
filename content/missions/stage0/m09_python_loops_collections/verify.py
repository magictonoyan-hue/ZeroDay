#!/usr/bin/env python3
import importlib.util, json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
diff = sys.argv[2] if len(sys.argv) > 2 else "zero"
spec = importlib.util.spec_from_file_location("sol", ws / "solution.py")
mod = importlib.util.module_from_spec(spec)
checks = []
try:
    spec.loader.exec_module(mod)
    r1 = mod.count_ips(["10.0.0.1", "10.0.0.2", "10.0.0.1"])
    checks.append({"name": "Подсчёт повторов", "passed": r1 == {"10.0.0.1": 2, "10.0.0.2": 1}, "message": f"Получено: {r1}"})
    r2 = mod.count_ips([])
    checks.append({"name": "Пустой список", "passed": r2 == {}, "message": f"Получено: {r2}"})
    if diff in ("bachelor", "master"):
        r3 = mod.count_ips([" 1.1.1.1 ", "", "   ", "1.1.1.1"])
        checks.append({"name": "Фильтрация пустых и пробелов", "passed": r3 == {"1.1.1.1": 2}, "message": f"Получено: {r3}"})
except Exception as e:
    checks.append({"name": "Выполнение кода", "passed": False, "message": f"{type(e).__name__}: {e}"})
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
