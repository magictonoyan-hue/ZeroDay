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
    r1 = mod.format_node("atx-01", 443, True)
    r2 = mod.format_node("db-02", 5432, False)
    checks.append({"name": "ONLINE формат", "passed": r1 == "atx-01:443 [ONLINE]", "message": f"Получено: {r1!r}"})
    checks.append({"name": "OFFLINE формат", "passed": r2 == "db-02:5432 [OFFLINE]", "message": f"Получено: {r2!r}"})
    if diff == "master":
        raised = False
        try:
            mod.format_node("bad", 99999, True)
        except ValueError:
            raised = True
        checks.append({"name": "[MASTER] ValueError на порту > 65535", "passed": raised, "message": "OK" if raised else "Ожидался ValueError"})
except Exception as e:
    checks.append({"name": "Выполнение кода", "passed": False, "message": f"{type(e).__name__}: {e}"})
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
