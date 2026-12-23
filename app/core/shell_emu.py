"""Pure-Python cross-platform POSIX shell emulator with REAL pipelines (|), redirects (> / >>),
command substitution $(...), for-loops, xargs, and core Unix utilities."""
from __future__ import annotations

import difflib
import hashlib
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
from collections import Counter
from pathlib import Path


def _run_stage(raw: str, cwd: Path, sandbox_root: Path, stdin_lines: list[str] | None) -> tuple[Path, list[str]]:
    try:
        parts = shlex.split(raw, posix=True)
    except ValueError as exc:
        return cwd, [f"parse error: {exc}"]
    if not parts:
        return cwd, []

    head, args = parts[0], parts[1:]
    out: list[str] = []
    new_cwd = cwd

    def _read_input(fname: str | None) -> list[str] | None:
        if fname:
            fp = (cwd / fname).resolve()
            if fp.is_file():
                return fp.read_text(encoding="utf-8", errors="replace").splitlines()
            return None
        return stdin_lines if stdin_lines is not None else []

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
            if not args and stdin_lines is not None:
                out = list(stdin_lines)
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
            invert = any("v" in f for f in flags)
            count_only = any("c" in f for f in flags)
            if non_flags:
                pat = non_flags[0]
                fname = non_flags[1] if len(non_flags) >= 2 else None
                data = _read_input(fname)
                if data is None:
                    out = [f"grep: {fname}: No such file or directory"]
                else:
                    rx = re.compile(re.escape(pat), re.IGNORECASE if icase else 0)
                    matches = [ln for ln in data if bool(rx.search(ln)) != invert]
                    out = [str(len(matches))] if count_only else matches
        elif head == "wc":
            flags = [a for a in args if a.startswith("-")]
            non_flags = [a for a in args if not a.startswith("-")]
            data = _read_input(non_flags[0] if non_flags else None)
            if data is None:
                out = [f"wc: {non_flags[0]}: No such file or directory"]
            else:
                if any("l" in f for f in flags):
                    out = [str(len(data))]
                else:
                    words = sum(len(ln.split()) for ln in data)
                    chars = sum(len(ln) + 1 for ln in data)
                    out = [f"{len(data)} {words} {chars}"]
        elif head in ("head", "tail"):
            n = 10
            non_flags = []
            i = 0
            while i < len(args):
                if args[i] == "-n" and i + 1 < len(args) and args[i + 1].isdigit():
                    n = int(args[i + 1]); i += 2; continue
                if args[i].startswith("-") and args[i][1:].isdigit():
                    n = int(args[i][1:]); i += 1; continue
                non_flags.append(args[i]); i += 1
            data = _read_input(non_flags[0] if non_flags else None)
            if data is None:
                out = [f"{head}: {non_flags[0]}: No such file or directory"]
            else:
                out = data[:n] if head == "head" else data[-n:]
        elif head == "sort":
            rev = "-r" in args
            numeric = "-n" in args
            non_flags = [a for a in args if not a.startswith("-")]
            data = _read_input(non_flags[0] if non_flags else None) or []
            if numeric:
                def _key(ln: str):
                    m = re.search(r"-?\d+", ln)
                    return int(m.group(0)) if m else 0
                out = sorted(data, key=_key, reverse=rev)
            else:
                out = sorted(data, reverse=rev)
        elif head == "uniq":
            cnt = "-c" in args
            non_flags = [a for a in args if not a.startswith("-")]
            data = _read_input(non_flags[0] if non_flags else None) or []
            if cnt:
                c = Counter(data)
                out = [f"{v:4d} {k}" for k, v in c.items()]
            else:
                seen: list[str] = []
                for ln in data:
                    if not seen or seen[-1] != ln:
                        seen.append(ln)
                out = seen
        elif head == "cut":
            delim = "\t"
            field = 1
            non_flags = []
            i = 0
            while i < len(args):
                if args[i] == "-d" and i + 1 < len(args):
                    delim = args[i + 1]; i += 2; continue
                if args[i].startswith("-d"):
                    delim = args[i][2:]; i += 1; continue
                if args[i] == "-f" and i + 1 < len(args) and args[i + 1].isdigit():
                    field = int(args[i + 1]); i += 2; continue
                if args[i].startswith("-f") and args[i][2:].isdigit():
                    field = int(args[i][2:]); i += 1; continue
                non_flags.append(args[i]); i += 1
            data = _read_input(non_flags[0] if non_flags else None) or []
            out = [ln.split(delim)[field - 1] if delim in ln and len(ln.split(delim)) >= field else ln for ln in data]
        elif head == "awk":
            non_flags = [a for a in args if not a.startswith("-")]
            if non_flags:
                prog = non_flags[0]
                fname = non_flags[1] if len(non_flags) >= 2 else None
                data = _read_input(fname) or []
                cols = [int(x) for x in re.findall(r"\$(\d+)", prog)]
                if cols:
                    for ln in data:
                        toks = ln.split()
                        vals = [toks[c - 1] if 1 <= c <= len(toks) else "" for c in cols]
                        out.append(" ".join(vals))
                else:
                    out = data
        elif head == "sed":
            non_flags = [a for a in args if not a.startswith("-")]
            if non_flags:
                expr = non_flags[0]
                fname = non_flags[1] if len(non_flags) >= 2 else None
                data = _read_input(fname) or []
                m = re.match(r"^s(.)(.*?)\1(.*?)\1(g?)$", expr)
                if m:
                    _, old, new, gflag = m.groups()
                    out = [re.sub(old, new, ln, count=0 if gflag == "g" else 1) for ln in data]
                else:
                    out = data
        elif head == "sha256sum":
            for a in args:
                fp = (cwd / a).resolve()
                if fp.is_file():
                    h = hashlib.sha256(fp.read_bytes()).hexdigest()
                    out.append(f"{h}  {a}")
                else:
                    out.append(f"sha256sum: {a}: No such file or directory")
        elif head == "diff":
            non_flags = [a for a in args if not a.startswith("-")]
            if len(non_flags) >= 2:
                f1 = (cwd / non_flags[0]).resolve()
                f2 = (cwd / non_flags[1]).resolve()
                if f1.is_file() and f2.is_file():
                    l1 = f1.read_text(encoding="utf-8", errors="replace").splitlines()
                    l2 = f2.read_text(encoding="utf-8", errors="replace").splitlines()
                    out = list(difflib.unified_diff(l1, l2, fromfile=non_flags[0], tofile=non_flags[1], lineterm=""))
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
                    out = [f"chmod: {fname}: No such file or directory"]
        elif head == "xargs":
            data = stdin_lines or []
            tokens = [tok for ln in data for tok in ln.split()]
            n_per = None
            replace_tok = None
            cmd_parts: list[str] = []
            i = 0
            while i < len(args):
                if args[i] == "-n" and i + 1 < len(args) and args[i + 1].isdigit():
                    n_per = max(1, int(args[i + 1])); i += 2; continue
                if args[i] == "-I" and i + 1 < len(args):
                    replace_tok = args[i + 1]; i += 2; continue
                cmd_parts = args[i:]
                break
            if not cmd_parts:
                cmd_parts = ["echo"]
            if replace_tok is not None:
                for ln in data:
                    if not ln.strip():
                        continue
                    sub_cmd = " ".join(shlex.quote(p.replace(replace_tok, ln.strip())) for p in cmd_parts)
                    new_cwd, sub_out = _run_stage(sub_cmd, new_cwd, sandbox_root, None)
                    out.extend(sub_out)
            elif n_per is not None:
                for k in range(0, len(tokens), n_per):
                    chunk = tokens[k:k + n_per]
                    sub_cmd = " ".join([shlex.quote(p) for p in cmd_parts] + [shlex.quote(t) for t in chunk])
                    new_cwd, sub_out = _run_stage(sub_cmd, new_cwd, sandbox_root, None)
                    out.extend(sub_out)
            elif tokens:
                sub_cmd = " ".join([shlex.quote(p) for p in cmd_parts] + [shlex.quote(t) for t in tokens])
                new_cwd, out = _run_stage(sub_cmd, new_cwd, sandbox_root, None)
        elif head in ("python3", "python"):
            proc = subprocess.run([sys.executable, *args], cwd=str(cwd), capture_output=True, text=True, timeout=8)
            txt = (proc.stdout + proc.stderr).strip()
            out = txt.splitlines()[:18] if txt else []
        else:
            out = [f"{head}: command not found (try 'help')"]
    except Exception as exc:
        out = [f"{head}: {exc}"]

    return new_cwd, out


def _expand_substitutions(raw: str, cwd: Path, sandbox_root: Path, depth: int = 0) -> str:
    """Recursively expand $(cmd) command substitutions safely inside sandbox_root."""
    if depth > 4 or "$(" not in raw:
        return raw
    out = []
    i = 0
    while i < len(raw):
        if raw[i] == "$" and i + 1 < len(raw) and raw[i + 1] == "(":
            # Match balanced parentheses
            j = i + 2
            lvl = 1
            while j < len(raw) and lvl > 0:
                if raw[j] == "(":
                    lvl += 1
                elif raw[j] == ")":
                    lvl -= 1
                j += 1
            if lvl == 0:
                inner = raw[i + 2:j - 1]
                _, inner_out = run_emu_command(inner, cwd, sandbox_root, _depth=depth + 1)
                out.append(" ".join(inner_out))
                i = j
                continue
        out.append(raw[i])
        i += 1
    return "".join(out)


def run_emu_command(cmd: str, cwd: Path, sandbox_root: Path, _depth: int = 0) -> tuple[Path, list[str]]:
    """Execute POSIX commands with pipelines (`|`), redirects (`>`/`>>`), `$(...)`, `for`-loops, and `xargs`."""
    raw = cmd.strip()
    if not raw:
        return cwd, []

    # Support `for VAR in items; do body; done`
    m_for = re.match(r"^for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\s+(.+?);\s*do\s+(.+?);\s*done\s*$", raw)
    if m_for:
        var_name, items_raw, body = m_for.groups()
        items_exp = _expand_substitutions(items_raw, cwd, sandbox_root, _depth)
        items: list[str] = []
        for tok in shlex.split(items_exp, posix=True):
            if any(ch in tok for ch in ("*", "?", "[")):
                matches = sorted(p.name for p in cwd.glob(tok))
                items.extend(matches if matches else [tok])
            else:
                items.append(tok)
        all_out: list[str] = []
        cur_cwd = cwd
        for val in items[:64]:
            sub_body = body.replace(f"${{{var_name}}}", val).replace(f"${var_name}", val)
            cur_cwd, sub_out = run_emu_command(sub_body, cur_cwd, sandbox_root, _depth=_depth + 1)
            all_out.extend(sub_out)
        return cur_cwd, all_out

    # Expand $(...) command substitutions
    raw = _expand_substitutions(raw, cwd, sandbox_root, _depth)

    redir_mode: str | None = None
    redir_target: Path | None = None
    for op in (">>", ">"):
        if f" {op} " in raw:
            left, right = raw.rsplit(f" {op} ", 1)
            raw = left.strip()
            redir_mode = "a" if op == ">>" else "w"
            redir_target = (cwd / right.strip().strip("'\"")).resolve()
            break

    # Split pipeline stages respecting quotes
    stages: list[str] = []
    cur = ""
    in_q: str | None = None
    for ch in raw:
        if ch in ("'", '"'):
            if in_q == ch:
                in_q = None
            elif in_q is None:
                in_q = ch
            cur += ch
        elif ch == "|" and in_q is None:
            if cur.strip():
                stages.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        stages.append(cur.strip())

    lines: list[str] | None = None
    new_cwd = cwd
    for st in stages:
        new_cwd, lines = _run_stage(st, new_cwd, sandbox_root, lines)
    out = lines or []

    if redir_target and redir_mode:
        if redir_target == sandbox_root or sandbox_root in redir_target.parents:
            redir_target.parent.mkdir(parents=True, exist_ok=True)
            with redir_target.open(redir_mode, encoding="utf-8") as f:
                if out:
                    f.write("\n".join(out) + "\n")
            return new_cwd, []
        return new_cwd, ["redirection blocked outside sandbox"]

    return new_cwd, out
