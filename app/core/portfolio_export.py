"""Export completed Capstone & Code Review solutions into a ready-to-push GitHub portfolio."""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

from app.core.paths import resource_path


def export_github_portfolio(db, dest_root: Path | None = None) -> tuple[Path, int]:
    """Create ~/ZeroDay_Portfolio/ with README.md, project summaries and lab snapshots."""
    if dest_root is None:
        dest_root = Path.home() / "ZeroDay_Portfolio"
    dest_root.mkdir(parents=True, exist_ok=True)

    prog = db.get_all_progress()
    prof = db.get_profile()
    xp = int(prof.get("xp", 0))
    rm_path = resource_path("content", "roadmap.json")
    rm = json.loads(rm_path.read_text(encoding="utf-8"))

    exported: list[dict] = []
    for tier in rm.get("tiers", []):
        for st in tier.get("stages", []):
            if st["id"] not in (14, 15, 16):
                continue
            for m in st.get("modules", []):
                mid = m["id"]
                mp = m.get("mission_path")
                if not mp:
                    continue
                done = prog.get(mid, {}).get("status") == "completed"
                src_dir = resource_path("content", "missions", mp)
                if not src_dir.exists():
                    continue
                out_dir = dest_root / mid
                if out_dir.exists():
                    shutil.rmtree(out_dir)
                out_dir.mkdir(parents=True, exist_ok=True)
                lab = src_dir / "lab"
                if lab.exists():
                    shutil.copytree(lab, out_dir / "lab")
                vp = src_dir / "verify.py"
                if vp.exists():
                    shutil.copy2(vp, out_dir / "verify.py")
                (out_dir / "README.md").write_text(
                    f"# {m['title']}\n\n{m.get('summary', '')}\n\n"
                    f"- Status: **{'Completed' if done else 'In Progress'}**\n"
                    f"- Run tests: `python3 verify.py lab`\n",
                    encoding="utf-8",
                )
                exported.append({"id": mid, "title": m["title"], "done": done})

    done_cnt = sum(1 for e in exported if e["done"])
    lines = [
        "# ZERO-DAY PROTOCOL — Security & Engineering Portfolio",
        "",
        f"> Generated on `{datetime.now().strftime('%Y-%m-%d %H:%M')}` · Total XP: **{xp}** · Completed Capstones/CR: **{done_cnt}/{len(exported)}**",
        "",
        "## Projects",
        "",
        "| Project | Status | Folder |",
        "| :--- | :-: | :--- |",
    ]
    for e in exported:
        lines.append(f"| {e['title']} | {'✅ Done' if e['done'] else '⏳ Ready'} | [`{e['id']}/`]({e['id']}/) |")
    lines.extend([
        "",
        "## Publish to GitHub",
        "```bash",
        "git init && git add . && git commit -m 'My ZERO-DAY PROTOCOL portfolio'",
        "git push -u origin main",
        "```",
    ])
    (dest_root / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dest_root, len(exported)
