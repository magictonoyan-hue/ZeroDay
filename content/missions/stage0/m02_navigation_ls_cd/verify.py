#!/usr/bin/env python3
import json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
target = ws / "found_key.txt"
val = target.read_text(encoding="utf-8").strip() if target.exists() else ""
checks = [
    {"name": "found_key.txt создан", "passed": target.exists(), "message": "Найден" if target.exists() else "Файл не найден"},
    {"name": "Ключ совпадает с .token", "passed": val == "KEY-ATX-9042", "message": f"Получено: {val!r}"},
]
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
