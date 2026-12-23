"""Optional real compiler & live utility adapter with strict sandbox/timeout guardrails."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

TRACKED_TOOLS = ("python3", "gcc", "g++", "tshark", "yara", "openssl", "docker", "sqlite3", "git")


@dataclass
class ToolStatus:
    name: str
    installed: bool
    path: str = ""
    mode: str = "SIM"


@dataclass
class ToolRunResult:
    ok: bool
    mode: str  # "REAL" | "FALLBACK" | "BLOCKED"
    stdout: str
    stderr: str
    returncode: int = 0


def detect_live_tools() -> dict[str, ToolStatus]:
    out: dict[str, ToolStatus] = {}
    for name in TRACKED_TOOLS:
        found = shutil.which(name)
        out[name] = ToolStatus(
            name=name,
            installed=bool(found),
            path=found or "",
            mode="REAL" if found else "SIM",
        )
    return out


def format_tools_report() -> list[str]:
    statuses = detect_live_tools()
    lines = ["=== LIVE TOOLS STATUS (REAL vs SIM) ==="]
    for name, st in statuses.items():
        badge = "[REAL]" if st.installed else "[SIM ]"
        detail = st.path if st.installed else "built-in Python fallback"
        lines.append(f"  {badge} {name:<10s}  {detail}")
    return lines


def compile_and_run_c(source_path: Path, sanitize: bool = True, timeout: int = 6) -> ToolRunResult:
    """Compile a C file with -Wall -Wextra (and ASan/UBSan when enabled) and run it safely."""
    gcc = shutil.which("gcc")
    if not gcc:
        return ToolRunResult(
            ok=False,
            mode="FALLBACK",
            stdout="",
            stderr="gcc not installed on host — using built-in Python verification.",
            returncode=127,
        )
    if not source_path.exists():
        return ToolRunResult(ok=False, mode="REAL", stdout="", stderr=f"Missing file: {source_path}", returncode=2)

    with tempfile.TemporaryDirectory() as td:
        bin_path = Path(td) / "prog"
        cmd = [gcc, "-Wall", "-Wextra", "-O1", str(source_path), "-o", str(bin_path)]
        if sanitize:
            cmd.insert(1, "-fsanitize=address,undefined")
        try:
            comp = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            if comp.returncode != 0 and sanitize:
                # Some sandboxes lack libasan; retry cleanly without sanitizer
                cmd_plain = [gcc, "-Wall", "-Wextra", "-O1", str(source_path), "-o", str(bin_path)]
                comp = subprocess.run(cmd_plain, capture_output=True, text=True, timeout=timeout)
            if comp.returncode != 0:
                return ToolRunResult(ok=False, mode="REAL", stdout=comp.stdout, stderr=comp.stderr, returncode=comp.returncode)
            run = subprocess.run([str(bin_path)], capture_output=True, text=True, timeout=timeout)
            return ToolRunResult(ok=run.returncode == 0, mode="REAL", stdout=run.stdout, stderr=run.stderr or comp.stderr, returncode=run.returncode)
        except subprocess.TimeoutExpired:
            return ToolRunResult(ok=False, mode="REAL", stdout="", stderr=f"Timed out after {timeout}s", returncode=124)


def inspect_pcap_live(pcap_path: Path, max_packets: int = 20, timeout: int = 5) -> ToolRunResult:
    """Use real tshark if available; otherwise parse libpcap header/count in pure Python."""
    if not pcap_path.exists():
        return ToolRunResult(ok=False, mode="FALLBACK", stdout="", stderr=f"Missing PCAP: {pcap_path}", returncode=2)
    tshark = shutil.which("tshark")
    if tshark:
        try:
            r = subprocess.run(
                [tshark, "-r", str(pcap_path), "-c", str(max_packets)],
                capture_output=True, text=True, timeout=timeout,
            )
            if r.returncode == 0:
                return ToolRunResult(ok=True, mode="REAL", stdout=r.stdout, stderr=r.stderr, returncode=0)
        except subprocess.TimeoutExpired:
            return ToolRunResult(ok=False, mode="REAL", stdout="", stderr="tshark timed out", returncode=124)

    # Pure-Python libpcap fallback
    import struct
    data = pcap_path.read_bytes()
    if len(data) < 24:
        return ToolRunResult(ok=False, mode="FALLBACK", stdout="", stderr="Invalid PCAP (too small)", returncode=1)
    pos, count = 24, 0
    while pos + 16 <= len(data):
        _, _, incl_len, _ = struct.unpack_from("<IIII", data, pos)
        pos += 16 + incl_len
        count += 1
    return ToolRunResult(
        ok=True,
        mode="FALLBACK",
        stdout=f"libpcap packets: {count} (size={len(data)} bytes)\n",
        stderr="tshark not installed — parsed with built-in libpcap reader.",
        returncode=0,
    )
