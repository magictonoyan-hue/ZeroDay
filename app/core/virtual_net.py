"""Multi-host virtual corporate lab network (HTB/Grey Hack style, 100% offline)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VirtualHost:
    ip: str
    hostname: str
    ports: str
    banner: str
    files: dict[str, str]


HOSTS: dict[str, VirtualHost] = {
    "10.10.0.1": VirtualHost("10.10.0.1", "gateway.lab", "22/ssh, 53/dns", "OpenSSH 9.6 / dnsmasq", {
        "routes.txt": "10.10.0.10 web.lab\n10.10.0.20 api.lab\n10.10.0.30 db.lab\n10.10.0.99 vault.lab",
    }),
    "10.10.0.10": VirtualHost("10.10.0.10", "web.lab", "22/ssh, 80/http, 443/https", "nginx 1.24.0", {
        "robots.txt": "User-agent: *\nDisallow: /backup-old",
        "note.txt": "Old API endpoint moved to 10.10.0.20 (api.lab).",
    }),
    "10.10.0.20": VirtualHost("10.10.0.20", "api.lab", "22/ssh, 8000/http", "FastAPI / uvicorn", {
        "health.json": '{"status": "ok", "db": "10.10.0.30"}',
    }),
    "10.10.0.30": VirtualHost("10.10.0.30", "db.lab", "22/ssh, 5432/postgres", "PostgreSQL 16 (internal)", {
        "alert.log": "Repeated failed logins detected from external range. Vault is at 10.10.0.99.",
    }),
    "10.10.0.99": VirtualHost("10.10.0.99", "vault.lab", "22/ssh, 8200/vault", "ATX Vault Server", {
        "flag.txt": "FLAG{multi_host_pivot_master_2026}",
    }),
    "10.10.0.55": VirtualHost("10.10.0.55", "rival.lab", "22/ssh, 8081/http", "KAI Street Rig (fictional lab)", {
        "note.txt": "Revenge arc complete! You traced KAI's mock rig safely inside the sandbox.",
        "flag.txt": "FLAG{neo_district_revenge_closed}",
    }),
}


def find_host(ref: str) -> VirtualHost | None:
    r = ref.strip().lower()
    if r in HOSTS:
        return HOSTS[r]
    for h in HOSTS.values():
        if h.hostname.lower() == r or h.hostname.split(".")[0].lower() == r:
            return h
    return None


def format_netscan() -> list[str]:
    lines = [f"=== NETSCAN 10.10.0.0/24 ({len(HOSTS)} hosts alive) ==="]
    for h in HOSTS.values():
        lines.append(f"  {h.ip:<12s} {h.hostname:<12s}  ports: {h.ports}")
    lines.append("Connect: ssh <ip|host>  (e.g. ssh vault.lab)")
    return lines
