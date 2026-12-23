"""Realistic messy/dirty enterprise dataset generator with ground-truth verification."""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DirtyDataset:
    name: str
    path: Path
    line_count: int
    ground_truth: dict
    summary: str


def generate_messy_auth_log(dest_dir: Path, lines: int = 5000, seed: int | None = None) -> DirtyDataset:
    """Generate a large messy auth.log with bad UTF-8 bytes, mixed timestamps & brute-force burst."""
    rng = random.Random(seed)
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_path = dest_dir / "messy_auth.log"
    attacker_ip = f"203.0.113.{rng.randint(20, 240)}"
    burst_count = rng.randint(18, 42)
    corrupt_count = max(3, lines // 500)

    chunks: list[bytes] = []
    normal_lines = max(10, lines - burst_count - corrupt_count)
    for i in range(normal_lines):
        user = rng.choice(["alice", "bob", "deploy", "metrics", "carol"])
        ip = f"10.0.{rng.randint(0, 5)}.{rng.randint(10, 250)}"
        if i % 2 == 0:
            line = f"Dec 24 01:{(i // 60) % 60:02d}:{i % 60:02d} srv-01 sshd[{1000 + i % 500}]: Accepted publickey for {user} from {ip} port 51234 ssh2\n"
        else:
            line = f"2026-12-24T01:{(i // 60) % 60:02d}:{i % 60:02d}Z srv-02 sshd[{2000 + i % 500}]: Failed password for {user} from {ip} port 44321 ssh2\n"
        chunks.append(line.encode("utf-8"))

    for j in range(burst_count):
        line = f"2026-12-24T02:14:{j % 60:02d}Z srv-01 sshd[9999]: Failed password for invalid user admin from {attacker_ip} port {50000 + j} ssh2\n"
        chunks.append(line.encode("utf-8"))

    # Inject realistic non-UTF-8 corrupt bytes
    for k in range(corrupt_count):
        chunks.append(b"Dec 24 02:15:00 srv-01 kernel: [corrupt] \xff\xfe\x80 binary noise\n")

    rng.shuffle(chunks)
    out_path.write_bytes(b"".join(chunks))
    return DirtyDataset(
        name="messy_auth.log",
        path=out_path,
        line_count=len(chunks),
        ground_truth={"attacker_ip": attacker_ip, "burst_fails": burst_count, "corrupt_lines": corrupt_count},
        summary=f"{len(chunks)} lines (mixed syslog/ISO + {corrupt_count} non-UTF-8 lines). Find attacker_ip with {burst_count} fails.",
    )


def generate_messy_jsonl(dest_dir: Path, records: int = 1000, seed: int | None = None) -> DirtyDataset:
    """Generate messy JSONL with broken JSON lines, inconsistent IP keys and hidden HIGH/CRITICAL alerts."""
    rng = random.Random(seed)
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_path = dest_dir / "messy_events.jsonl"
    high_count = 0
    broken_count = 0
    rows: list[str] = []
    for i in range(records):
        if i % 97 == 0:
            rows.append("{truncated json line " + str(i))
            broken_count += 1
            continue
        sev = rng.choices(["LOW", "INFO", "MEDIUM", "HIGH", "CRITICAL"], weights=[35, 35, 20, 7, 3])[0]
        if sev in ("HIGH", "CRITICAL"):
            high_count += 1
        ip_key = rng.choice(["src_ip", "src", "client_ip"])
        payload = {ip_key: f"10.1.{rng.randint(0,9)}.{rng.randint(1,254)}", "severity": sev.lower() if i % 3 == 0 else sev, "id": i}
        rows.append(json.dumps(payload))

    out_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return DirtyDataset(
        name="messy_events.jsonl",
        path=out_path,
        line_count=len(rows),
        ground_truth={"high_or_critical": high_count, "broken_json": broken_count},
        summary=f"{len(rows)} JSONL lines ({broken_count} corrupt JSON). Count HIGH+CRITICAL events.",
    )


def generate_messy_csv(dest_dir: Path, rows: int = 200, seed: int | None = None) -> DirtyDataset:
    """Generate messy CSV with UTF-8 BOM, extra whitespace, mixed casing and duplicate inactive admins."""
    rng = random.Random(seed)
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_path = dest_dir / "messy_users.csv"
    admins = {f"adm_{i}" for i in range(rng.randint(3, 6))}
    lines = ["user , role , active "]
    for adm in sorted(admins):
        lines.append(f" {adm} , {'ADMIN' if rng.random() > 0.5 else 'admin'} , 0 ")
        if rng.random() > 0.5:
            lines.append(f"{adm},admin,0")  # duplicate!
    for i in range(rows):
        role = rng.choice(["user", "viewer", "editor", "admin"])
        active = "1" if role == "admin" else rng.choice(["0", "1"])
        lines.append(f" user_{i} , {role} , {active} ")
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")
    return DirtyDataset(
        name="messy_users.csv",
        path=out_path,
        line_count=len(lines) - 1,
        ground_truth={"inactive_admins": sorted(admins)},
        summary=f"UTF-8 BOM CSV with whitespace/dupes. Find {len(admins)} unique inactive admins.",
    )
