"""Purely educational, local real-time Red vs Blue wave simulator (no external network)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class AttackWave:
    index: int
    name: str
    src_ip: str
    target: str
    countermeasure: str  # "firewall_ip" | "rate_limit" | "sqli_patch" | "egress_block"
    log_line: str
    damage_per_sec: float


def build_scenario_waves(difficulty: str = "zero") -> list[AttackWave]:
    speed_mult = 0.6 if difficulty == "zero" else (1.0 if difficulty == "bachelor" else 1.55)
    return [
        AttackWave(
            0, "Port Scan", "185.14.92.7", "web.lab.local", "firewall_ip",
            "[WARN] 185.14.92.7 -> web.lab.local SYN scan on ports 22,80,443,5432,8080",
            3.2 * speed_mult,
        ),
        AttackWave(
            1, "Brute Force", "185.14.92.7", "auth-gw", "rate_limit",
            "[ALERT] 185.14.92.7 POST /login 401 (12 attempts/sec — rate limit required)",
            4.5 * speed_mult,
        ),
        AttackWave(
            2, "SQLi Probe", "198.51.100.42", "auth-db", "sqli_patch",
            "[CRITICAL] 198.51.100.42 GET /item?id=1' OR '1'='1 -> patch parameterized query!",
            5.5 * speed_mult,
        ),
        AttackWave(
            3, "Data Exfiltration", "198.51.100.42", "egress-fw", "egress_block",
            "[CRITICAL] Unexpected outbound burst 10.10.0.10 -> 198.51.100.42:8443",
            6.5 * speed_mult,
        ),
    ]
