#!/usr/bin/env python3
import json, os, stat, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
diff = sys.argv[2] if len(sys.argv) > 2 else "zero"
script = ws / "check.sh"
flag = ws / "verified.flag"
is_exec = script.exists() and bool(os.stat(script).st_mode & stat.S_IXUSR)
checks = [
    {"name": "check.sh исполняемый (owner +x)", "passed": is_exec, "message": "OK" if is_exec else "Используй chmod +x check.sh"},
    {"name": "verified.flag создан", "passed": flag.exists() and flag.read_text(encoding="utf-8").strip() == "PERMISSIONS_OK", "message": "OK" if flag.exists() else "Запусти ./check.sh"},
]
if diff == "master" and script.exists():
    mode = stat.S_IMODE(os.stat(script).st_mode)
    checks.append({"name": "[MASTER] Строгие права 0700", "passed": mode == 0o700, "message": f"Текущие права: {oct(mode)}"})
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
