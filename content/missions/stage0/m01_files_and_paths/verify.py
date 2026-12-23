#!/usr/bin/env python3
import json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
diff = sys.argv[2] if len(sys.argv) > 2 else "zero"
checks = []

report = ws / "report.txt"
checks.append({"name": "Файл report.txt существует", "passed": report.exists(), "message": "Найден" if report.exists() else "Создай файл report.txt"})
val = report.read_text(encoding="utf-8").strip() if report.exists() else ""
checks.append({"name": "Содержимое report.txt == READY_ATX", "passed": val == "READY_ATX", "message": f"Получено: {val!r}"})

if diff == "master":
    node = ws / "notes" / "node.txt"
    nval = node.read_text(encoding="utf-8").strip() if node.exists() else ""
    checks.append({"name": "[MASTER] notes/node.txt == ATX-01", "passed": nval == "ATX-01", "message": f"Получено: {nval!r}"})

passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
