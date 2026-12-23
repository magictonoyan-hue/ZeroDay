"""Optional Docker Compose adapter for the real 3-container lab network (gateway, web, vault)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from app.core.paths import resource_path

COMPOSE_FILE = resource_path("docker_lab", "docker-compose.yml")


def docker_available() -> bool:
    return bool(shutil.which("docker"))


def docker_lab_status() -> list[str]:
    if not docker_available():
        return [
            "[SIM] Docker is not installed on this host.",
            "  3-container compose file is ready at: docker_lab/docker-compose.yml",
            "  Use built-in offline network instead: netscan  |  ssh vault.lab",
        ]
    try:
        r = subprocess.run(
            ["docker", "compose", "-f", str(COMPOSE_FILE), "ps"],
            capture_output=True, text=True, timeout=6,
        )
        txt = (r.stdout or r.stderr).strip()
        return ["=== DOCKER 3-NODE LAB ===", *(txt.splitlines()[:10] or ["(no running containers)"])]
    except Exception as exc:
        return [f"[WARN] docker status error: {exc}"]


def docker_lab_up() -> list[str]:
    if not docker_available():
        return ["[SIM] Docker not installed — use 'netscan' and 'ssh vault.lab' (offline)."]
    try:
        r = subprocess.run(
            ["docker", "compose", "-f", str(COMPOSE_FILE), "up", "-d"],
            capture_output=True, text=True, timeout=45,
        )
        if r.returncode == 0:
            return ["[PASS] 3-container lab UP! Web: http://127.0.0.1:8088"]
        return [f"[FAIL] docker compose up failed: {(r.stderr or r.stdout).strip()[:60]}"]
    except Exception as exc:
        return [f"[FAIL] {exc}"]


def docker_lab_down() -> list[str]:
    if not docker_available():
        return ["[SIM] Docker not installed."]
    try:
        r = subprocess.run(
            ["docker", "compose", "-f", str(COMPOSE_FILE), "down"],
            capture_output=True, text=True, timeout=20,
        )
        return ["[OK] 3-container lab stopped." if r.returncode == 0 else f"[FAIL] {r.stderr[:60]}"]
    except Exception as exc:
        return [f"[FAIL] {exc}"]
