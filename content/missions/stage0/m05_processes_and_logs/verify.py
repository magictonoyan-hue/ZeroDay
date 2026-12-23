#!/usr/bin/env python3
import json, sys
from pathlib import Path

ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
out_f = ws / "stdout.log"
err_f = ws / "stderr.log"
out_t = out_f.read_text(encoding="utf-8") if out_f.exists() else ""
err_t = err_f.read_text(encoding="utf-8") if err_f.exists() else ""
checks = [
    {"name": "stdout.log содержит INFO и не содержит ERROR", "passed": "INFO" in out_t and "ERROR" not in out_t, "message": out_t.strip()[:80]},
    {"name": "stderr.log содержит ERROR", "passed": "ERROR" in err_t, "message": err_t.strip()[:80]},
]
passed = all(c["passed"] for c in checks)
print(json.dumps({"passed": passed, "score": sum(c["passed"] for c in checks), "max_score": len(checks), "checks": checks}, ensure_ascii=False))
sys.exit(0 if passed else 1)
