#!/usr/bin/env python3
import json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
diff = sys.argv[2] if len(sys.argv) > 2 else "zero"
crit = ws / "critical.log"
lines = [ln for ln in crit.read_text(encoding="utf-8").splitlines() if ln.strip()] if crit.exists() else []
only_crit = bool(lines) and all("CRITICAL" in ln for ln in lines)
checks = [
    {"name": "Файл critical.log создан", "passed": crit.exists(), "message": "Найден" if crit.exists() else "Создай critical.log"},
    {"name": "Ровно 3 строки CRITICAL", "passed": len(lines) == 3 and only_crit, "message": f"Строк: {len(lines)}, валидных: {only_crit}"},
]
if diff == "master":
    cnt = ws / "count.txt"
    cval = cnt.read_text(encoding="utf-8").strip() if cnt.exists() else ""
    checks.append({"name": "[MASTER] count.txt == 3", "passed": cval == "3", "message": f"Получено: {cval!r}"})
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
