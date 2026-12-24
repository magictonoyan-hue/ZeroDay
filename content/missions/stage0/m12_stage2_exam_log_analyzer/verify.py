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
    out_file = ws / "summary.json"
    res = mod.analyze_log(str(ws / "access.log"), str(out_file))
    checks.append({"name": "total_valid == 6", "passed": res.get("total_valid") == 6, "message": f"Получено: {res.get('total_valid')}"})
    checks.append({"name": "error_count == 4", "passed": res.get("error_count") == 4, "message": f"Получено: {res.get('error_count')}"})
    checks.append({"name": "top_ip ∈ {'10.0.0.5', '10.0.0.9'}", "passed": res.get("top_ip") in ("10.0.0.5", "10.0.0.9"), "message": f"Получено: {res.get('top_ip')}"})
    saved = json.loads(out_file.read_text(encoding="utf-8")) if out_file.exists() else {}
    checks.append({"name": "summary.json записан корректно", "passed": saved == res, "message": "OK" if saved == res else f"Несовпадение: {saved}"})
    if diff == "master":
        empty = ws / "empty.log"
        empty.write_text("CORRUPT\n\n", encoding="utf-8")
        er = mod.analyze_log(str(empty), str(ws / "empty_summary.json"))
        checks.append({"name": "[MASTER] Полностью битый лог", "passed": er.get("total_valid") == 0 and er.get("top_ip") is None, "message": f"Получено: {er}"})
except Exception as e:
    checks.append({"name": "Выполнение кода", "passed": False, "message": f"{type(e).__name__}: {e}"})
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
