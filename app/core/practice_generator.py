"""Procedural Endless Practice Mode generator with real auto-verification."""
from __future__ import annotations

import base64
import codecs
import ipaddress
import random
import string
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.config import DATA_DIR

PRACTICE_DIR = DATA_DIR / "practice"

CATEGORIES = [
    ("linux_logs", "Linux / Logs"),
    ("python_coding", "Python Coding"),
    ("sql_sqli", "SQL & SQLi"),
    ("networks_cidr", "Networks / CIDR"),
    ("crypto_encoding", "Crypto / Encoding"),
    ("security_tools", "Security Tools"),
]

CATEGORY_LABELS = dict(CATEGORIES)


@dataclass
class PracticeTask:
    id: str
    category: str
    difficulty: str
    title: str
    prompt: str
    input_mode: str  # "line" | "code"
    artifact_text: str = ""
    artifact_path: Path | None = None
    starter_code: str = ""
    hint: str = ""
    xp: int = 40
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class PracticeVerdict:
    passed: bool
    message: str
    xp_awarded: int = 0


def _rand_ip(rng: random.Random, private: bool = True) -> str:
    if private:
        return f"10.{rng.randint(0, 20)}.{rng.randint(0, 20)}.{rng.randint(2, 250)}"
    return f"{rng.choice([45, 77, 91, 138, 172, 185, 198])}.{rng.randint(1, 250)}.{rng.randint(1, 250)}.{rng.randint(2, 250)}"


class PracticeGenerator:
    """Generates infinite randomized drills across 5 cybersecurity & CS domains."""

    def __init__(self, out_dir: Path | None = None) -> None:
        self.out_dir = out_dir or PRACTICE_DIR
        self.out_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, category: str, difficulty: str = "zero", seed: int | None = None) -> PracticeTask:
        rng = random.Random(seed)
        if category == "linux_logs":
            return self._gen_linux_log(rng, difficulty)
        if category == "python_coding":
            return self._gen_python_coding(rng, difficulty)
        if category == "sql_sqli":
            return self._gen_sql_sqli(rng, difficulty)
        if category == "networks_cidr":
            return self._gen_networks_cidr(rng, difficulty)
        if category == "security_tools":
            return self._gen_security_tools(rng, difficulty)
        return self._gen_crypto_encoding(rng, difficulty)

    def _gen_linux_log(self, rng: random.Random, difficulty: str) -> PracticeTask:
        total_lines = 30 if difficulty == "zero" else (200 if difficulty == "bachelor" else 1000)
        attacker_ip = _rand_ip(rng, private=False)
        normal_ips = [_rand_ip(rng, private=True) for _ in range(max(4, total_lines // 20))]
        attack_count = 6 if difficulty == "zero" else (18 if difficulty == "bachelor" else 42)
        lines: list[str] = []
        log_name = rng.choice(["auth.log", "access.log"])

        for i in range(total_lines - attack_count):
            ts = f"2026-12-{rng.randint(1,28):02d} {rng.randint(0,23):02d}:{rng.randint(0,59):02d}:{rng.randint(0,59):02d}"
            ip = rng.choice(normal_ips)
            if log_name == "auth.log":
                lines.append(f"{ts} INFO sshd: Accepted publickey for user{rng.randint(1,9)} from {ip}")
            else:
                lines.append(f"{ip} - [{ts}] GET /docs/{rng.randint(1,9)} 200")

        for _ in range(attack_count):
            ts = f"2026-12-15 03:{rng.randint(10,55):02d}:{rng.randint(0,59):02d}"
            if log_name == "auth.log":
                lines.append(f"{ts} ERROR sshd: Failed password for root from {attacker_ip}")
            else:
                lines.append(f"{attacker_ip} - [{ts}] POST /login 401")

        rng.shuffle(lines)
        full_text = "\n".join(lines) + "\n"
        path = self.out_dir / f"drill_{log_name}"
        path.write_text(full_text, encoding="utf-8")

        preview = "\n".join(lines[:35]) + (f"\n... (ещё {len(lines) - 35} строк в файле {path})" if len(lines) > 35 else "")
        xp = 35 if difficulty == "zero" else (55 if difficulty == "bachelor" else 80)
        return PracticeTask(
            id=f"log_{rng.randint(1000,9999)}",
            category="linux_logs",
            difficulty=difficulty,
            title=f"Триаж {log_name} ({total_lines} строк)",
            prompt=f"Найди самый активный подозрительный IP (много ошибок 401 / Failed password) в файле `{log_name}` ({total_lines} строк).\nВведи только IP-адрес.",
            input_mode="line",
            artifact_text=preview,
            artifact_path=path,
            hint=f"В терминале можно быстро найти командой: grep -E 'Failed|401' {path} | sort | uniq -c | sort -nr | head",
            xp=xp,
            meta={"answer": attacker_ip},
        )

    def _gen_python_coding(self, rng: random.Random, difficulty: str) -> PracticeTask:
        kind = rng.choice(["filter_gt", "freq_dict", "sum_errors"])
        xp = 45 if difficulty == "zero" else (65 if difficulty == "bachelor" else 90)
        if kind == "filter_gt":
            thresh = rng.randint(10, 50)
            sample = [rng.randint(1, 90) for _ in range(8)]
            return PracticeTask(
                id=f"py_{rng.randint(1000,9999)}",
                category="python_coding",
                difficulty=difficulty,
                title=f"Python: фильтрация значений > {thresh}",
                prompt=f"Реализуй функцию `solve(nums: list[int]) -> list[int]`, возвращающую только числа строго больше `{thresh}` в исходном порядке.",
                input_mode="code",
                starter_code=f"def solve(nums: list[int]) -> list[int]:\n    return [x for x in nums if x > 0]  # поправь порог на {thresh}\n",
                artifact_text=f"Пример входа: {sample}",
                hint=f"Используй list comprehension: `[x for x in nums if x > {thresh}]`.",
                xp=xp,
                meta={"kind": kind, "thresh": thresh, "tests": [sample, [], [thresh, thresh + 1, thresh - 1]]},
            )
        if kind == "freq_dict":
            items = [rng.choice(["GET", "POST", "PUT", "ERR"]) for _ in range(9)]
            return PracticeTask(
                id=f"py_{rng.randint(1000,9999)}",
                category="python_coding",
                difficulty=difficulty,
                title="Python: частотный словарь",
                prompt="Реализуй `solve(items: list[str]) -> dict[str, int]`, возвращающую количество вхождений каждого элемента.",
                input_mode="code",
                starter_code="def solve(items: list[str]) -> dict[str, int]:\n    counts = {}\n    # TODO\n    return counts\n",
                artifact_text=f"Пример входа: {items}",
                hint="В цикле: `counts[x] = counts.get(x, 0) + 1`.",
                xp=xp,
                meta={"kind": kind, "tests": [items, [], ["A", "B", "A"]]},
            )
        sample = [rng.choice([200, 200, 301, 400, 401, 404, 500]) for _ in range(10)]
        return PracticeTask(
            id=f"py_{rng.randint(1000,9999)}",
            category="python_coding",
            difficulty=difficulty,
            title="Python: подсчёт ошибок HTTP (>= 400)",
            prompt="Реализуй `solve(codes: list[int]) -> int`, возвращающую количество HTTP-статусов >= 400.",
            input_mode="code",
            starter_code="def solve(codes: list[int]) -> int:\n    # TODO\n    return 0\n",
            artifact_text=f"Пример входа: {sample}",
            hint="Попробуй: `return sum(1 for c in codes if c >= 400)`.",
            xp=xp,
            meta={"kind": kind, "tests": [sample, [], [200, 399, 400, 503]]},
        )

    def _gen_sql_sqli(self, rng: random.Random, difficulty: str) -> PracticeTask:
        table = rng.choice(["users", "accounts", "sessions", "api_keys"])
        col = rng.choice(["username", "email", "token", "owner"])
        vuln = f'query = f"SELECT * FROM {table} WHERE {col} = \'{{user_input}}\'"'
        xp = 45 if difficulty == "zero" else (65 if difficulty == "bachelor" else 90)
        return PracticeTask(
            id=f"sql_{rng.randint(1000,9999)}",
            category="sql_sqli",
            difficulty=difficulty,
            title=f"SQL & SQLi: защита запроса к таблице `{table}`",
            prompt=(
                f"Ниже показан небезопасный SQL-запрос с подстановкой строки (риск SQL-инъекции).\n"
                f"Напиши безопасный **параметризованный** SQL-запрос с placeholder `?` (без f-строки и конкатенации).\n"
                f"Пример формата: `SELECT * FROM <table> WHERE <col> = ?`"
            ),
            input_mode="line",
            artifact_text=vuln,
            hint=f"Замени `'{{user_input}}'` на `?` (параметризованный запрос SQLite).",
            xp=xp,
            meta={"table": table, "col": col},
        )

    def _gen_networks_cidr(self, rng: random.Random, difficulty: str) -> PracticeTask:
        prefix = rng.choice([24, 25, 26, 27, 28]) if difficulty == "zero" else rng.choice([20, 22, 23, 24, 25, 26, 27, 28, 29])
        oct1 = rng.choice([10, 172, 192])
        oct2 = 168 if oct1 == 192 else (16 if oct1 == 172 else rng.randint(0, 50))
        oct3 = rng.randint(0, 240)
        oct4 = rng.randint(1, 250)
        net = ipaddress.IPv4Network(f"{oct1}.{oct2}.{oct3}.{oct4}/{prefix}", strict=False)
        qtype = rng.choice(["usable_hosts", "network_addr", "membership"])
        xp = 40 if difficulty == "zero" else (60 if difficulty == "bachelor" else 85)

        if qtype == "usable_hosts":
            usable = max(0, net.num_addresses - 2)
            return PracticeTask(
                id=f"net_{rng.randint(1000,9999)}",
                category="networks_cidr",
                difficulty=difficulty,
                title=f"CIDR: число хостов в /{prefix}",
                prompt=f"Сколько **полезных (usable)** IPv4-адресов хостов в подсети `{net}` (без адреса сети и broadcast)?\nВведи целое число.",
                input_mode="line",
                artifact_text=f"Подсеть: {net}\nМаска: {net.netmask}",
                hint=f"Формула: 2^(32 - {prefix}) - 2 = 2^{32 - prefix} - 2.",
                xp=xp,
                meta={"answer": str(usable)},
            )
        if qtype == "network_addr":
            sample_ip = f"{oct1}.{oct2}.{oct3}.{oct4}"
            return PracticeTask(
                id=f"net_{rng.randint(1000,9999)}",
                category="networks_cidr",
                difficulty=difficulty,
                title=f"CIDR: адрес сети для /{prefix}",
                prompt=f"Какой **адрес сети (network address)** у IP `{sample_ip}/{prefix}`?",
                input_mode="line",
                artifact_text=f"IP: {sample_ip}/{prefix}\nМаска: {net.netmask}",
                hint="Обнули биты хоста за пределами длины префикса.",
                xp=xp,
                meta={"answer": str(net.network_address)},
            )
        # membership
        inside = rng.choice([True, False])
        test_ip = str(list(net.hosts())[0]) if inside and list(net.hosts()) else f"{oct1}.{oct2}.{(oct3 + 17) % 255}.10"
        real_in = ipaddress.IPv4Address(test_ip) in net
        return PracticeTask(
            id=f"net_{rng.randint(1000,9999)}",
            category="networks_cidr",
            difficulty=difficulty,
            title="CIDR: принадлежность IP к подсети",
            prompt=f"Принадлежит ли IP `{test_ip}` подсети `{net}`?\nОтветь `yes` или `no`.",
            input_mode="line",
            artifact_text=f"Подсеть: {net} (диапазон {net.network_address} .. {net.broadcast_address})",
            hint="Сравни адрес с диапазоном [network_address, broadcast_address].",
            xp=xp,
            meta={"answer": "yes" if real_in else "no"},
        )

    def _gen_security_tools(self, rng: random.Random, difficulty: str) -> PracticeTask:
        bank = [
            ("Каким флагом `nmap` включают определение версий сервисов на открытых портах?", "-sV", "Nmap scan flags: `-sV` = Service Version detection.", "Флаг из двух символов + V."),
            ("Каким флагом `sqlmap` перечисляют список баз данных учебного стенда?", "--dbs", "sqlmap: `-u <url> --dbs --batch`", "Начинается с `--d...`"),
            ("Какая утилита показывает системные вызовы ядра Linux, которые делает процесс?", "strace", "Пример: `strace -e openat,connect ./sample_bin`", "Созвучно с system trace."),
            ("Какая утилита извлекает читаемые ASCII/UTF-8 строки из бинарного файла ELF?", "strings", "Пример: `strings -n 6 ./sample_bin`", "Английское слово «строки»."),
            ("Из вывода nmap: `22/tcp open ssh`, `80/tcp open http`, `5432/tcp open postgres`. Какой порт относится к PostgreSQL?", "5432", "PORT     STATE SERVICE\n22/tcp   open  ssh\n80/tcp   open  http\n5432/tcp open  postgres", "Стандартный порт PostgreSQL."),
            ("Из вывода ffuf: `/docs [200]`, `/health [200]`, `/backup-old [200]`. Какая директория выглядит подозрительной находкой?", "/backup-old", "/docs [Status: 200]\n/health [Status: 200]\n/backup-old [Status: 200]", "Старая резервная копия."),
        ]
        prompt, ans, art, hint = rng.choice(bank)
        xp = 40 if difficulty == "zero" else (60 if difficulty == "bachelor" else 85)
        return PracticeTask(
            id=f"tool_{rng.randint(1000,9999)}",
            category="security_tools",
            difficulty=difficulty,
            title="Security Tools: флаги и анализ вывода",
            prompt=prompt,
            input_mode="line",
            artifact_text=art,
            hint=hint,
            xp=xp,
            meta={"answer": ans},
        )

    def _gen_crypto_encoding(self, rng: random.Random, difficulty: str) -> PracticeTask:
        secret = "ATX-" + "".join(rng.choices(string.ascii_uppercase + string.digits, k=6))
        layers = ["base64"] if difficulty == "zero" else (["rot13", "base64"] if difficulty == "bachelor" else ["xor", "hex", "base64"])
        data = secret
        xor_key = rng.randint(17, 120)
        desc_steps = []

        for layer in layers:
            if layer == "rot13":
                data = codecs.encode(data, "rot_13")
                desc_steps.append("ROT13")
            elif layer == "base64":
                data = base64.b64encode(data.encode("utf-8")).decode("ascii")
                desc_steps.append("Base64")
            elif layer == "hex":
                data = data.encode("utf-8").hex()
                desc_steps.append("Hex")
            elif layer == "xor":
                raw = bytes([b ^ xor_key for b in data.encode("utf-8")])
                data = raw.hex()
                desc_steps.append(f"XOR(key=0x{xor_key:02x})->hex")

        xp = 40 if difficulty == "zero" else (65 if difficulty == "bachelor" else 95)
        chain_txt = " -> ".join(desc_steps)
        return PracticeTask(
            id=f"cry_{rng.randint(1000,9999)}",
            category="crypto_encoding",
            difficulty=difficulty,
            title=f"Кодировки: {chain_txt}",
            prompt="Расшифруй/декодируй строку в обратном порядке шагов и введи исходный токен `ATX-...`.",
            input_mode="line",
            artifact_text=f"Цепочка кодирования: {chain_txt}\nЗакодированная строка:\n{data}",
            hint=f"Разворачивай шаги в обратную сторону: {' <- '.join(desc_steps)}.",
            xp=xp,
            meta={"answer": secret},
        )

    def verify(self, task: PracticeTask, user_input: str) -> PracticeVerdict:
        ans = user_input.strip()
        if not ans:
            return PracticeVerdict(False, "Введи ответ или код перед проверкой.")

        if task.category == "python_coding":
            ns: dict[str, Any] = {}
            try:
                exec(user_input, {"__builtins__": __builtins__}, ns)
                fn = ns.get("solve")
                if not callable(fn):
                    return PracticeVerdict(False, "Не найдена функция `solve(...)`.")
                kind = task.meta["kind"]
                for sample in task.meta["tests"]:
                    got = fn(list(sample))
                    if kind == "filter_gt":
                        exp = [x for x in sample if x > task.meta["thresh"]]
                    elif kind == "freq_dict":
                        exp = {}
                        for x in sample:
                            exp[x] = exp.get(x, 0) + 1
                    else:
                        exp = sum(1 for c in sample if c >= 400)
                    if got != exp:
                        return PracticeVerdict(False, f"Неверно на входе {sample}: получено {got!r}, ожидалось {exp!r}")
                return PracticeVerdict(True, "Все автотесты пройдены! Отличная работа.", task.xp)
            except Exception as exc:
                return PracticeVerdict(False, f"Ошибка выполнения: {type(exc).__name__}: {exc}")

        if task.category == "sql_sqli":
            norm = " ".join(ans.lower().split())
            table = task.meta["table"].lower()
            col = task.meta["col"].lower()
            safe = (
                "?" in norm
                and f"from {table}" in norm
                and f"where {col}" in norm
                and "{" not in norm
                and "f\"" not in norm
                and "f'" not in norm
            )
            if safe:
                return PracticeVerdict(True, "Запрос безопасно параметризован через `?`!", task.xp)
            return PracticeVerdict(False, f"Проверь, что используется `SELECT * FROM {table} WHERE {col} = ?` без f-строк и `{{...}}`.")

        expected = str(task.meta.get("answer", "")).strip()
        if ans.lower() == expected.lower():
            return PracticeVerdict(True, f"Верно! Точный ответ: `{expected}`.", task.xp)
        return PracticeVerdict(False, f"Пока неверно. Попробуй ещё раз (подсказка доступна ниже).")
