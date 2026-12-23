"""Randomized anti-memorization exams + conceptual interview Q&A for all 13 stages."""
from __future__ import annotations

import hashlib
import random
import re
from dataclasses import dataclass, field


@dataclass
class ExamChallenge:
    stage: int
    seed: int
    title: str
    prompt: str
    expected: str
    unit_hint: str
    interview_q: str
    interview_keywords: list[str]
    interview_explanation: str
    meta: dict = field(default_factory=dict)

    def check_answer(self, answer: str) -> bool:
        a = re.sub(r"\s+", "", answer.strip().lower())
        e = re.sub(r"\s+", "", self.expected.strip().lower())
        return a == e

    def check_interview(self, answer: str) -> tuple[bool, int, int]:
        low = answer.strip().lower()
        hits = sum(1 for kw in self.interview_keywords if kw.lower() in low)
        needed = min(2, len(self.interview_keywords))
        return hits >= needed, hits, len(self.interview_keywords)


class ExamGenerator:
    """Generates fresh randomized practical exams across all 13 stages."""

    def generate(self, stage: int, seed: int | None = None) -> ExamChallenge:
        if seed is None:
            seed = random.SystemRandom().randint(100000, 999999)
        rng = random.Random(seed)
        fn = getattr(self, f"_stage_{stage}", self._stage_default)
        return fn(stage, seed, rng)

    def _stage_1(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        user = rng.choice(["operator", "analyst", "svc_web", "backup"])
        perms = rng.choice([("rwx", "r-x", "---", "750"), ("rw-", "r--", "---", "640"), ("rwx", "---", "---", "700"), ("rwx", "r-x", "r-x", "755")])
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 1 · Linux права и chmod",
            prompt=f"Переведи права `{perms[0]}{perms[1]}{perms[2]}` для файла пользователя `{user}` в восьмеричную запись (3 цифры).",
            expected=perms[3],
            unit_hint="Формат: 3 цифры, например 750",
            interview_q="Зачем давать файлу с секретами права 600 вместо 644?",
            interview_keywords=["чтени", "владел", "друг", "остальн", "root", "секрет", "read", "owner", "other"],
            interview_explanation="600 разрешает чтение и запись только владельцу файла; 644 позволяет читать его любому локальному пользователю.",
        )

    def _stage_2(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        nums = [rng.randint(1, 20) for _ in range(5)]
        thresh = rng.randint(5, 14)
        ans = str(sum(x for x in nums if x >= thresh))
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 2 · Python фильтрация",
            prompt=f"Дан список `{nums}`. Чему равна сумма элементов `>= {thresh}`?",
            expected=ans,
            unit_hint="Целое число",
            interview_q="Чем set отличается от list при проверке `x in container`?",
            interview_keywords=["o(1)", "o(n)", "хэш", "hash", "быстр", "перебор", "уникальн"],
            interview_explanation="Поиск в set работает за O(1) благодаря хэш-таблице, а в list — за O(n) линейным перебором.",
        )

    def _stage_3(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        n = rng.choice([64, 128, 256, 512, 1024, 4096])
        import math
        ans = str(int(math.log2(n)))
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 3 · Алгоритмы и бинарный поиск",
            prompt=f"Сколько шагов максимум (log2 N) нужно бинарному поиску в отсортированном массиве из `{n}` элементов?",
            expected=ans,
            unit_hint="Целое число",
            interview_q="Почему нельзя применять бинарный поиск к неотсортированному списку?",
            interview_keywords=["отсорт", "половин", "поряд", "гарант", "sort", "half", "order"],
            interview_explanation="Бинарный поиск отбрасывает половину массива, опираясь на монотонность отсортированного порядка.",
        )

    def _stage_4(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        fail_n = rng.randint(2, 4)
        ip_a = f"10.0.{rng.randint(1,9)}.{rng.randint(10,99)}"
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 4 · SQL и защита от SQLi",
            prompt=f"В таблице `events(ip, status)` у `{ip_a}` ровно {fail_n} строк `FAIL`. Какое ключевое слово SQL фильтрует группы ПОСЛЕ `GROUP BY`?",
            expected="HAVING",
            unit_hint="Одно слово SQL",
            interview_q="Чем параметризованный запрос `?` лучше f-строки в SQL?",
            interview_keywords=["данн", "код", "инъекц", "раздел", "sqli", "data", "query", "injection"],
            interview_explanation="Параметризация отделяет текст SQL-запроса от данных, поэтому пользовательский ввод не может изменить структуру команды.",
        )

    def _stage_5(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        page_sz = 4096
        page = rng.randint(1, 9)
        off = rng.randint(1, 4095)
        addr = page * page_sz + off
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 5 · ОС и виртуальная память",
            prompt=f"При размере страницы `4096` байт какой номер страницы (`addr // 4096`) соответствует адресу `{addr}`?",
            expected=str(page),
            unit_hint="Целое число",
            interview_q="Что такое double free и чем он опасен?",
            interview_keywords=["повтор", "освобожд", "куч", "heap", "память", "поврежд", "free", "уязвим"],
            interview_explanation="Повторный вызов free() для одного блока повреждает метаданные аллокатора кучи и может привести к сбою или выполнению кода.",
        )

    def _stage_6(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        prefix = rng.choice([24, 25, 26, 27, 28])
        usable = (2 ** (32 - prefix)) - 2
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 6 · Сети и CIDR",
            prompt=f"Сколько usable IP-адресов хостов в подсети `192.168.10.0/{prefix}` (без адреса сети и broadcast)?",
            expected=str(usable),
            unit_hint="Целое число",
            interview_q="Чем TCP отличается от UDP на уровне надёжности доставки?",
            interview_keywords=["соедин", "handshake", "подтверж", "ack", "потер", "быстр", "reliable", "order"],
            interview_explanation="TCP устанавливает соединение (3-way handshake), подтверждает доставку и сохраняет порядок; UDP отправляет датаграммы без этих гарантий.",
        )

    def _stage_7(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        flag = rng.choice(["HttpOnly", "Secure", "SameSite"])
        desc = {
            "HttpOnly": "запрещает JavaScript читать cookie через document.cookie",
            "Secure": "разрешает отправку cookie только по HTTPS",
            "SameSite": "снижает риск CSRF при кросс-сайтовых запросах",
        }[flag]
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 7 · Web AppSec",
            prompt=f"Какой флаг `Set-Cookie` {desc}?",
            expected=flag,
            unit_hint="Название флага cookie",
            interview_q="Почему при IDOR недостаточно проверить только факт входа пользователя?",
            interview_keywords=["владел", "прав", "доступ", "чуж", "объект", "owner", "authorization", "authz"],
            interview_explanation="Аутентификация проверяет КТО пользователь, а авторизация (владение объектом) — ЧТО ему разрешено читать или менять.",
        )

    def _stage_8(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        word = f"atx-{rng.randint(1000,9999)}"
        sha = hashlib.sha256(word.encode()).hexdigest()[:12]
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 8 · Криптография",
            prompt=f"Вычисли первые 12 hex-символов SHA-256 от строки `{word}` (в нижнем регистре).",
            expected=sha,
            unit_hint="12 символов hex",
            interview_q="Зачем для сравнения HMAC-подписи использовать hmac.compare_digest вместо ==?",
            interview_keywords=["врем", "timing", "постоян", "утечк", "байт", "constant", "side"],
            interview_explanation="Обычный == останавливается на первом несовпавшем символе, что может раскрывать длину совпадения по времени (timing attack).",
        )

    def _stage_9(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        perms = rng.choice([("rwx", "YES"), ("r-x", "NO"), ("rw-", "NO"), ("rwx", "YES")])
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 9 · Бинарный hardening",
            prompt=f"Сегмент памяти имеет права `{perms[0]}`. Нарушает ли он политику W^X (NX/DEP)? Ответь `YES` или `NO`.",
            expected=perms[1],
            unit_hint="YES или NO",
            interview_q="Как Stack Canary защищает адрес возврата на стеке?",
            interview_keywords=["канарей", "секрет", "переполн", "сравн", "ret", "заверш", "overflow", "stack"],
            interview_explanation="Перед адресом возврата кладётся случайное значение; если переполнение буфера его изменило, функция аварийно завершится до ret.",
        )

    def _stage_10(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        ent = round(rng.uniform(7.35, 7.98), 2)
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 10 · Триаж артефактов",
            prompt=f"У секции `.packed` энтропия Шеннона равна `{ent}` (порог `7.2`). Флаг `HIGH_ENTROPY`: `YES` или `NO`?",
            expected="YES",
            unit_hint="YES или NO",
            interview_q="Зачем в отчётах обезвреживать (defang) URL и IP (hxxp, [.])?",
            interview_keywords=["клик", "случайн", "безопасн", "аналитик", "ссылк", "click", "safe", "report"],
            interview_explanation="Defanging предотвращает случайный переход по потенциально вредоносной ссылке и авто-парсинг в почтовых клиентах.",
        )

    def _stage_11(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        cves = rng.randint(1, 5)
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 11 · DevSecOps",
            prompt=f"В отчёте Trivy найдено `{cves}` CRITICAL CVE с доступным фиксом. Решение CI release gate: `PASS` или `BLOCK`?",
            expected="BLOCK",
            unit_hint="PASS или BLOCK",
            interview_q="Почему нельзя запускать продакшен-контейнер от пользователя root?",
            interview_keywords=["привиле", "побег", "ущерб", "миним", "хост", "escape", "least", "privilege"],
            interview_explanation="Запуск от non-root ограничивает возможности атакующего внутри контейнера и снижает ущерб при уязвимости побега.",
        )

    def _stage_12(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        tp = rng.randint(4, 9)
        fp = rng.randint(1, 3)
        prec = round(tp / (tp + fp), 2)
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 12 · DFIR & SIEM",
            prompt=f"Правило Sigma дало `TP={tp}`, `FP={fp}`. Вычисли `Precision = TP / (TP + FP)`, округли до 2 знаков.",
            expected=f"{prec:.2f}".rstrip("0").rstrip(".") if str(prec).endswith("0") else f"{prec:.2f}",
            unit_hint="Например: 0.75",
            interview_q="Зачем фиксировать SHA-256 улики сразу при изъятии (Chain of Custody)?",
            interview_keywords=["целост", "неизмен", "доказ", "подмен", "суд", "integrity", "tamper"],
            interview_explanation="Совпадение хэша до и после анализа доказывает, что файл не был изменён или подменён.",
        )

    def _stage_13(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        mode = rng.choice([("0o4755", "YES"), ("0o0755", "NO"), ("0o4750", "YES"), ("0o0644", "NO")])
        return ExamChallenge(
            stage=stage, seed=seed,
            title="Экзамен 13 · Защитный аудит Linux",
            prompt=f"Файл имеет права `{mode[0]}`. Установлен ли на нём бит SUID (`0o4000`)? Ответь `YES` или `NO`.",
            expected=mode[1],
            unit_hint="YES или NO",
            interview_q="Почему для SSRF нужно использовать allowlist доменов, а не только блокировать 127.0.0.1?",
            interview_keywords=["обход", "метадан", "алиас", "ipv6", "белый", "169.254", "bypass", "allowlist"],
            interview_explanation="Чёрный список легко обойти (альтернативная запись IP, IPv6, DNS-редирект), а allowlist разрешает только проверенные адреса.",
        )

    def _stage_default(self, stage: int, seed: int, rng: random.Random) -> ExamChallenge:
        return self._stage_1(1, seed, rng)
