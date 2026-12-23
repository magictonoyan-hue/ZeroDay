#!/usr/bin/env python3
import json, subprocess, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
script = ws / "solution.sh"
if script.exists():
    subprocess.run(["bash", str(script)], cwd=str(ws), capture_output=True, text=True, timeout=8)
summary = ws / "audit_summary.txt"
text = summary.read_text(encoding="utf-8") if summary.exists() else ""
lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
checks = [
    {"name": "audit_summary.txt создан", "passed": summary.exists(), "message": "OK" if summary.exists() else "Нет файла"},
    {"name": "Строка ERRORS=4", "passed": "ERRORS=4" in lines, "message": f"Содержимое: {lines}"},
    {"name": "Строка SERVICE=atx-auth-gateway", "passed": "SERVICE=atx-auth-gateway" in lines, "message": f"Содержимое: {lines}"},
]
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
