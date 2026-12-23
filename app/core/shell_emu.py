"""Pure-Python cross-platform shell command emulator (works identically on Windows, macOS & Linux)."""
from __future__ import annotations

import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
from pathlib import Path


def run_emu_command(cmd: str, cwd: Path, sandbox_root: Path) -> tuple[Path, list[str]]:
    """Execute basic POSIX commands purely in Python inside sandbox_root.
    Returns (new_cwd, output_lines).
    """
    raw = cmd.strip()
    if not raw:
        return cwd, []

    # Support output redirection: `... > file` or `... >> file`
    redir_mode: str | None = None
    redir_target: Path | None = None
    for op in (">>", ">"):
        if f" {op} " in raw:
            left, right = raw.rsplit(f" {op} ", 1)
            raw = left.strip()
            redir_mode = "a" if op == ">>" else "w"
            redir_target = (cwd / right.strip().strip("'\"")).resolve()
            break

    try:
        parts = shlex.split(raw, posix=True)
    except ValueError as exc:
        return cwd, [f"parse error: {exc}"]
    if not parts:
        return cwd, []

    head = parts[0]
    args = parts[1:]
    out: list[str] = []
    new_cwd = cwd

    try:
        if head == "pwd":
            out = [str(cwd)]
        elif head == "ls":
            show_all = any(a.startswith("-") and "a" in a for a in args)
            targets = [a for a in args if not a.startswith("-")] or ["."]
            tdir = (cwd / targets[0]).resolve()
            if not tdir.exists():
                out = [f"ls: {targets[0]}: No such file or directory"]
            elif tdir.is_file():
                out = [tdir.name]
            else:
                entries = sorted(tdir.iterdir(), key=lambda p: p.name.lower())
                names = [p.name + ("/" if p.is_dir() else "") for p in entries if show_all or not p.name.startswith(".")]
                out = ["  ".join(names)] if names else []
        elif head == "cd":
            arg = args[0] if args else "."
            cand = (sandbox_root if arg in ("~", "/") else (cwd / arg)).resolve()
            if cand.exists() and cand.is_dir() and (cand == sandbox_root or sandbox_root in cand.parents):
                new_cwd = cand
            else:
                out = [f"cd: {arg}: No such file or directory"]
        elif head == "cat":
            for a in args:
                fp = (cwd / a).resolve()
                if fp.exists() and fp.is_file():
                    out.extend(fp.read_text(encoding="utf-8", errors="replace").splitlines())
                else:
                    out.append(f"cat: {a}: No such file or directory")
        elif head == "echo":
            out = [" ".join(args)]
        elif head == "mkdir":
            for a in [x for x in args if not x.startswith("-")]:
                (cwd / a).mkdir(parents=True, exist_ok=True)
        elif head == "touch":
            for a in args:
                fp = cwd / a
                fp.parent.mkdir(parents=True, exist_ok=True)
                fp.touch(exist_ok=True)
        elif head == "rm":
            rec = any(a.startswith("-") and "r" in a for a in args)
            for a in [x for x in args if not x.startswith("-")]:
                tp = (cwd / a).resolve()
                if not tp.exists():
                    out.append(f"rm: {a}: No such file or directory")
                elif tp.is_dir():
                    if rec:
                        shutil.rmtree(tp)
                    else:
                        out.append(f"rm: {a}: Is a directory")
                else:
                    tp.unlink()
        elif head == "cp":
            non_flags = [x for x in args if not x.startswith("-")]
            if len(non_flags) >= 2:
                src = (cwd / non_flags[0]).resolve()
                dst = (cwd / non_flags[1]).resolve()
                if src.is_dir():
                    shutil.copytree(src, dst, dirs_exist_ok=True)
                elif src.is_file():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                else:
                    out.append(f"cp: {non_flags[0]}: No such file or directory")
        elif head == "mv":
            if len(args) >= 2:
                src = (cwd / args[0]).resolve()
                dst = (cwd / args[1]).resolve()
                if src.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(src), str(dst))
                else:
                    out.append(f"mv: {args[0]}: No such file or directory")
        elif head == "grep":
            flags = [a for a in args if a.startswith("-")]
            non_flags = [a for a in args if not a.startswith("-")]
            icase = any("i" in f for f in flags)
            count_only = any("c" in f for f in flags)
            if len(non_flags) >= 2:
                pat, fname = non_flags[0], non_flags[1]
                fp = (cwd / fname).resolve()
                if fp.is_file():
                    rx = re.compile(re.escape(pat), re.IGNORECASE if icase else 0)
                    matches = [ln for ln in fp.read_text(encoding="utf-8", errors="replace").splitlines() if rx.search(ln)]
                    out = [str(len(matches))] if count_only else matches
                else:
                    out = [f"grep: {fname}: No such file or directory"]
        elif head == "find":
            start = (cwd / (args[0] if args and not args[0].startswith("-") else ".")).resolve()
            name_pat = None
            if "-name" in args:
                idx = args.index("-name")
                if idx + 1 < len(args):
                    name_pat = args[idx + 1]
            if start.exists():
                for p in sorted(start.rglob("*")):
                    if name_pat is None or p.match(name_pat):
                        try:
                            out.append(str(p.relative_to(cwd)))
                        except ValueError:
                            out.append(str(p))
        elif head == "chmod":
            if len(args) >= 2:
                mode_s, fname = args[0], args[1]
                fp = (cwd / fname).resolve()
                if fp.exists():
                    if mode_s == "+x":
                        os.chmod(fp, os.stat(fp).st_mode | stat.S_IXUSR)
                    elif re.match(r"^[0-7]{3,4}$", mode_s):
                        os.chmod(fp, int(mode_s, 8))
                else:
                    out.append(f"chmod: {fname}: No such file or directory")
        elif head in ("python3", "python"):
            proc = subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True, text=True, timeout=8)
            txt = (proc.stdout + proc.stderr).strip()
            out = txt.splitlines()[:18] if txt else []
        else:
            out = [f"{head}: command not found (try 'help')"]
    except Exception as exc:
        out = [f"{head}: {exc}"]

    if redir_target and redir_mode:
        if redir_target == sandbox_root or sandbox_root in redir_target.parents:
            redir_target.parent.mkdir(parents=True, exist_ok=True)
            mode = "a" if redir_mode == "a" else "w"
            with redir_target.open(mode, encoding="utf-8") as f:
                if out:
                    f.write("\n".join(out) + "\n")
            return new_cwd, []
        return new_cwd, ["redirection blocked outside sandbox"]

    return new_cwd, out
