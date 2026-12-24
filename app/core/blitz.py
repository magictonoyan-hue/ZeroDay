"""Fast, high-energy Hacker Blitz micro-challenges for instant dopamine + muscle memory."""
from __future__ import annotations

import random

QUESTIONS: list[tuple[str, tuple[str, ...], str]] = [
    ("Команда, чтобы ПРОЧИТАТЬ файл notes.txt?", ("cat", "cat notes.txt"), "cat = открыть и прочитать файл"),
    ("Команда, чтобы НАЙТИ слово 'error' в файле?", ("grep", "grep error"), "grep = поиск по тексту (как Ctrl+F)"),
    ("Команда, чтобы просто НАПЕЧАТАТЬ текст на экран?", ("echo",), "echo = напечатать строку"),
    ("Символ ТРУБЫ (вывод левой команды → в правую)?", ("|", "pipe"), "| = конвейер (pipe)"),
    ("Символ, чтобы ДОПИСАТЬ в конец файла (не стереть)?", (">>",), ">> = дописать; > = перезаписать"),
    ("Символ, чтобы ПЕРЕЗАПИСАТЬ файл заново?", (">",), "> = перезаписать файл"),
    ("Флаг grep: не различать БОЛЬШИЕ и маленькие буквы?", ("-i",), "-i = ignore case"),
    ("Флаг grep/uniq: ПОСЧИТАТЬ количество совпадений?", ("-c",), "-c = count"),
    ("Флаг wc: посчитать только количество СТРОК?", ("-l",), "-l = lines"),
    ("Команда: показать ПЕРВЫЕ 5 строк файла?", ("head", "head -n 5", "head -5"), "head -n 5 = первые 5 строк"),
    ("Команда: показать ПОСЛЕДНИЕ строки лога?", ("tail", "tail -n 5", "tail -5"), "tail = хвост (конец) файла"),
    ("Как перейти на папку НАЗАД (выше)?", ("cd ..", ".."), ".. = папка на уровень выше"),
    ("Команда: узнать, В КАКОЙ папке я сейчас?", ("pwd",), "pwd = print working directory"),
    ("Как разрешить запуск скрипта run.sh?", ("chmod +x", "chmod +x run.sh", "+x"), "chmod +x = сделать исполняемым"),
    ("Какой порт по умолчанию у SSH?", ("22",), "SSH = порт 22"),
    ("Какой порт по умолчанию у HTTP?", ("80",), "HTTP = порт 80"),
    ("Какой порт по умолчанию у HTTPS?", ("443",), "HTTPS = порт 443"),
    ("Декодируй Base64: aGVsbG8=", ("hello",), "base64('hello') = aGVsbG8="),
    ("Какой символ означает 'ДОМАШНЯЯ папка'?", ("~",), "~ = home directory"),
    ("Какой символ заменяет 'ЛЮБЫЕ символы' (*.txt)?", ("*",), "* = wildcard (что угодно)"),
    ("Две команды подряд, 2-я ТОЛЬКО если 1-я OK?", ("&&",), "&& = логическое И для команд"),
    ("Символ для передачи каждого вывода трубы как аргумента?", ("xargs",), "xargs = строки → аргументы команды"),
]


class HackerBlitz:
    def __init__(self) -> None:
        self.active = False
        self.combo = 0
        self.score = 0
        self.q: tuple[str, tuple[str, ...], str] | None = None

    def start(self) -> list[str]:
        self.active = True
        self.combo = 0
        self.score = 0
        return ["=== ⚡ HACKER BLITZ MODE (стоп: blitz stop) ==="] + self.next_q()

    def next_q(self) -> list[str]:
        self.q = random.choice(QUESTIONS)
        return [f"⚡ [COMBO ×{max(1, self.combo)}] {self.q[0]}"]

    def check(self, raw: str) -> tuple[bool, int, int, list[str]]:
        if not self.active or not self.q:
            return False, 0, 0, []
        ans = raw.strip().lower()
        if ans in ("blitz stop", "stop", "exit", "quit"):
            self.active = False
            sc = self.score
            return True, 0, 0, [f"■ BLITZ завершён! Очков: {sc}. Крутая разминка!"]
        prompt, valid, hint = self.q
        ok = ans in valid
        if ok:
            self.combo += 1
            xp = 25 * min(4, self.combo)
            cr = 10
            self.score += 1
            lines = [f"✓ ВЕРНО! COMBO ×{self.combo}  (+{xp} XP, +{cr} CR)  [{hint}]"]
            lines.extend(self.next_q())
            return True, xp, cr, lines
        else:
            self.combo = 0
            lines = [f"✗ Мимо! Правильно: {valid[0]}  —  {hint}"]
            lines.extend(self.next_q())
            return False, 0, 0, lines
