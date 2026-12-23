"""Safe dual-mode ToolRunner with strict local-target Guardrail and realistic lab simulator."""
from __future__ import annotations

import re
import shutil
from dataclasses import dataclass
from urllib.parse import urlparse

ALLOWED_HOST_PATTERNS = (
    r"^127\.0\.0\.1(:\d+)?$",
    r"^localhost(:\d+)?$",
    r"^10\.10\.0\.\d+(:\d+)?$",
    r"^192\.168\.56\.\d+(:\d+)?$",
    r"^[a-z0-9-]+\.lab\.local(:\d+)?$",
    r"^lab\.local(:\d+)?$",
    r"^app\.local(:\d+)?$",
)

NETWORK_TOOLS = {"nmap", "sqlmap", "ffuf", "gobuster", "nikto", "hydra", "curl", "nc", "whois", "dig", "subfinder"}


@dataclass
class ToolRunResult:
    allowed: bool
    mode: str  # "system" | "sandbox_sim" | "blocked"
    output: str
    hint: str = ""


def is_tool_installed(binary: str) -> bool:
    return shutil.which(binary) is not None


def _is_safe_target(token: str) -> bool:
    candidate = token.strip().strip("'\"")
    if "://" in candidate:
        parsed = urlparse(candidate)
        host = parsed.netloc or parsed.path
    else:
        host = candidate.split("/")[0]
    host = host.lower()
    return any(re.match(pat, host) for pat in ALLOWED_HOST_PATTERNS)


def check_guardrail(command: str) -> tuple[bool, str]:
    """Ensure scanning/audit commands only target approved local lab hosts."""
    parts = command.strip().split()
    if not parts:
        return False, "Пустая команда."
    tool = parts[0].lower()
    if tool not in NETWORK_TOOLS:
        return True, ""

    # Look for URLs, IPv4 addresses, or domain-like targets
    found_targets: list[str] = []
    for p in parts[1:]:
        clean = p.strip("'\"")
        if clean.startswith("-"):
            continue
        if "://" in clean or re.match(r"^\d{1,3}(\.\d{1,3}){3}(:\d+)?$", clean) or (
            "." in clean and not clean.endswith((".txt", ".pcap", ".pem", ".ini", ".cfg", ".log", ".json", ".py", ".sh", ".bin"))
        ):
            found_targets.append(clean)

    for tgt in found_targets:
        if not _is_safe_target(tgt):
            return (
                False,
                f"[GUARDRAIL BLOCKED] Цель `{tgt}` не входит в локальную песочницу!\n"
                f"Разрешены только учебные цели: `127.0.0.1`, `localhost`, `10.10.0.*`, `*.lab.local`.",
            )
    return True, ""


class ToolRunner:
    """Safe sandbox simulator for real security CLI flags against fictional lab targets."""

    def execute(self, command: str) -> ToolRunResult:
        cmd = command.strip()
        if not cmd:
            return ToolRunResult(False, "blocked", "Введи команду учебного инструмента.")

        ok, reason = check_guardrail(cmd)
        if not ok:
            return ToolRunResult(False, "blocked", reason, "Замени цель на учебный хост (например `10.10.0.10` или `http://web.lab.local`).")

        head = cmd.split()[0].lower()
        low = cmd.lower()

        if head == "nmap":
            lines = [
                "[SANDBOX] Starting Nmap 7.95 (isolated lab simulation)",
                "Nmap scan report for web.lab.local (10.10.0.10)",
                "Host is up (0.0012s latency).",
                "PORT     STATE SERVICE  VERSION",
                "22/tcp   open  ssh      OpenSSH 9.6p1" if "-sv" in low else "22/tcp   open  ssh",
                "80/tcp   open  http     nginx 1.24.0 (ATX Lab)" if "-sv" in low else "80/tcp   open  http",
                "443/tcp  open  https    nginx 1.24.0 (TLS 1.3)" if "-sv" in low else "443/tcp  open  https",
                "5432/tcp open  postgres PostgreSQL 16 (internal only)" if ("-p-" in low or "5432" in low) else "8080/tcp open  http-alt FastAPI uvicorn",
            ]
            if "-sc" in low:
                lines.append("|_http-title: ATX-OS Lab Portal (Demo)")
                lines.append("|_ssh-hostkey: ED25519 (sandbox key)")
            return ToolRunResult(True, "sandbox_sim", "\n".join(lines), "Совет: добавь `-sV -sC` для версий сервисов и безопасных скриптов.")

        if head == "sqlmap":
            if "patched" in low or "safe" in low:
                return ToolRunResult(
                    True, "sandbox_sim",
                    "[SANDBOX] sqlmap against patched endpoint...\n"
                    "[INFO] testing parameter 'id'\n"
                    "[CRITICAL] parameter 'id' does NOT appear to be injectable (parameterized query verified!).\n"
                    "✓ Патч работает: инъекция устранена.",
                )
            out = [
                "[SANDBOX] sqlmap/1.8 (educational lab simulation)",
                "[INFO] testing connection to target URL (web.lab.local)",
                "[INFO] parameter 'id' appears to be dynamic (sandbox SQLite)",
            ]
            if "--dbs" in low:
                out += ["available databases [2]:", "[*] atx_lab_db", "[*] information_schema"]
            elif "--tables" in low:
                out += ["Database: atx_lab_db", "[2 tables]", "+----------+", "| items    |", "| demo_usr |", "+----------+"]
            elif "--dump" in low:
                out += ["Table: items (3 synthetic entries)", "| 1 | lab_widget | public |", "| 2 | training_key | LAB-SQLI-PATCH-ME |", "Следующий шаг: исправь запрос в коде на параметризованный (`?`) и проверь `/patched`!"]
            else:
                out += ["[INFO] используй `--dbs --batch` -> `--tables` -> `--dump`, затем исправь код!"]
            return ToolRunResult(True, "sandbox_sim", "\n".join(out))

        if head in ("ffuf", "gobuster"):
            return ToolRunResult(
                True, "sandbox_sim",
                "[SANDBOX] Directory enumeration on web.lab.local\n"
                "/health               [Status: 200, Size: 18]\n"
                "/docs                 [Status: 200, Size: 1240]\n"
                "/admin-preview        [Status: 403, Size: 162]\n"
                "/backup-old           [Status: 200, Size: 890]  <-- находка: старый каталог!",
            )

        if head == "nikto":
            return ToolRunResult(
                True, "sandbox_sim",
                "[SANDBOX] Nikto v2.5 -> http://web.lab.local\n"
                "+ Server: nginx/1.24.0\n"
                "+ Missing header: Content-Security-Policy (CSP)\n"
                "+ Missing header: X-Content-Type-Options: nosniff\n"
                "+ /backup-old/ found (directory indexing enabled).",
            )

        if head == "hydra":
            return ToolRunResult(
                True, "sandbox_sim",
                "[SANDBOX] Hydra educational rate-limit test -> 127.0.0.1\n"
                "[ATTEMPT 1..4] HTTP 401 Unauthorized\n"
                "[ATTEMPT 5] HTTP 429 Too Many Requests (Rate Limit triggered!)\n"
                "Вывод: защита от перебора активна — 5 попыток в минуту.",
            )

        if head in ("tshark", "tcpdump"):
            return ToolRunResult(
                True, "sandbox_sim",
                "[SANDBOX] Reading capture.pcap (synthetic lab traffic)\n"
                "1  0.001  10.10.0.5 -> 10.10.0.10  TCP  51422 -> 80 [SYN]\n"
                "2  0.002  10.10.0.10 -> 10.10.0.5  TCP  80 -> 51422 [SYN, ACK]\n"
                "3  0.004  10.10.0.5 -> 10.10.0.10  HTTP GET /api/status HTTP/1.1\n"
                "4  0.011  10.10.0.5 -> 10.10.0.10  HTTP POST /login (plaintext HTTP! -> нужен TLS 1.3)",
            )

        if head == "openssl":
            if "rand" in low:
                return ToolRunResult(True, "sandbox_sim", "9f4c2b8a1e7d0356c4a8b12d9e0f4a7c2b3d5e6f8a1b2c3d4e5f60718293a4b5")
            return ToolRunResult(
                True, "sandbox_sim",
                "[SANDBOX] Certificate:\n"
                "  Subject: CN = web.lab.local\n"
                "  Issuer:  CN = ATX-OS Lab CA\n"
                "  Public Key Algorithm: id-ecPublicKey (P-256)\n"
                "  Validity: Not Before Dec 2026 / Not After Dec 2027",
            )

        if head in ("john", "hashcat"):
            return ToolRunResult(
                True, "sandbox_sim",
                "[SANDBOX] Auditing synthetic weak hashes (demo_hashes.txt)\n"
                "Weak MD5 entry matched dictionary in 0.01s -> используйте Argon2id + соль >= 16 байт!",
            )

        if head in ("curl", "dig", "whois", "subfinder", "nc", "iptables"):
            samples = {
                "curl": "HTTP/1.1 200 OK\nServer: nginx/1.24.0\nContent-Type: application/json\n\n{\"status\": \"ok\", \"lab\": \"web.lab.local\"}",
                "dig": "web.lab.local.  300  IN  A  10.10.0.10\nweb.lab.local.  300  IN  TXT  \"v=spf1 -all\"",
                "whois": "Domain Name: lab.local\nRegistrar: ATX-OS Internal Registry\nStatus: active (isolated sandbox)",
                "subfinder": "web.lab.local\napi.lab.local\nauth.lab.local\ndocs.lab.local",
                "nc": "Connection to 127.0.0.1 8080 port [tcp/http-alt] succeeded!",
                "iptables": "Chain INPUT (policy DROP)\n pkts bytes target  prot opt in  out  source     destination\n  128  9420 ACCEPT  tcp  --  *   *    0.0.0.0/0  0.0.0.0/0  tcp dpt:443\n   42  3100 ACCEPT  tcp  --  *   *    10.10.0.0/24 0.0.0.0/0 tcp dpt:22",
            }
            return ToolRunResult(True, "sandbox_sim", f"[SANDBOX]\n{samples[head]}")

        if head in ("file", "strings", "objdump", "gdb", "strace", "r2", "radare2"):
            bsamples = {
                "file": "./sample_bin: ELF 64-bit LSB pie executable, x86-64, dynamically linked, not stripped",
                "strings": "/lib64/ld-linux-x86-64.so.2\nATX_LAB_CONFIG=/etc/atx.conf\nCHECK_OK\nCHECK_DENIED",
                "objdump": "0000000000001149 <main>:\n  1149: push rbp\n  114a: mov rbp, rsp\n  114d: call verify_token\n  1152: pop rbp\n  1153: ret",
                "gdb": "(gdb) Breakpoint 1 at 0x1149: file lab.c, line 12.\n(gdb) r -> rax=0x0, rbx=0x7fffffffe100",
                "strace": "openat(AT_FDCWD, \"config.ini\", O_RDONLY) = 3\nread(3, \"mode=strict\\n\", 128) = 12\nclose(3) = 0",
                "r2": "[0x00001149]> afl\n0x00001149 main\n0x00001180 verify_token",
                "radare2": "[0x00001149]> afl\n0x00001149 main\n0x00001180 verify_token",
            }
            return ToolRunResult(True, "sandbox_sim", f"[SANDBOX]\n{bsamples[head]}")

        return ToolRunResult(
            True, "sandbox_sim",
            f"[SANDBOX] Инструмент `{head}` выполнен в учебном режиме.\nКоманда: {cmd}",
        )

    def send_http_repeater(self, method: str, url: str, headers_text: str, body: str) -> tuple[bool, str]:
        """Simplified safe Burp-style HTTP Repeater targeting only local lab URLs."""
        ok, reason = check_guardrail(f"curl {url}")
        if not ok:
            return False, reason

        hdrs = headers_text.lower()
        notes = []
        status = "200 OK"
        resp_body = '{"status": "ok", "endpoint": "' + url + '"}'

        if "admin" in url.lower() and "x-role: admin" not in hdrs and "authorization: bearer" not in hdrs:
            status = "403 Forbidden"
            resp_body = '{"error": "Admin role or valid Bearer JWT required"}'
            notes.append("Подсказка: проверь заголовок `Authorization: Bearer ...` или RBAC.")
        elif "'" in url or "'" in body or "or 1=1" in (url + body).lower():
            status = "400 Bad Request"
            resp_body = '{"error": "Suspicious SQL syntax rejected by parameterized query guard"}'
            notes.append("Защита сработала: параметризованный запрос не пропускает инъекцию!")
        elif "authorization: bearer" in hdrs:
            resp_body = '{"status": "authenticated", "role": "lab_student", "note": "JWT signature checked"}'
            notes.append("Токен проверен на стороне сервера (exp/aud/signature).")

        resp_lines = [
            f"HTTP/1.1 {status}",
            "Server: nginx/1.24.0 (ATX-Lab)",
            "Content-Security-Policy: default-src 'self'",
            "X-Content-Type-Options: nosniff",
            "Content-Type: application/json",
            "",
            resp_body,
        ]
        if notes:
            resp_lines += ["", "--- Анализ безопасности ---", *notes]
        return True, "\n".join(resp_lines)
