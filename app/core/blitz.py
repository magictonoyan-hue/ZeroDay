"""Beginner-friendly Hacker Blitz: clear A/B/C choices so you learn fast from round 1!"""
from __future__ import annotations

import random

# (question, options_tuple, correct_index_1_based, short_explanation)
QUESTIONS: list[tuple[str, tuple[str, str, str], int, str]] = [
    ("Как ПРОЧИТАТЬ файл notes.txt?", ("cat notes.txt", "rm notes.txt", "cd notes.txt"), 1, "cat = открыть и прочитать файл"),
    ("Как НАЙТИ слово 'hi' внутри файла?", ("echo hi", "grep hi log.txt", "pwd"), 2, "grep = поиск по тексту (как Ctrl+F)"),
    ("Как просто НАПЕЧАТАТЬ текст на экран?", ("ls", "echo привет", "mkdir"), 2, "echo = напечатать текст"),
    ("Как посмотреть СПИСОК файлов в папке?", ("ls", "cat", "rm"), 1, "ls = показать, что лежит в папке"),
    ("Как перейти НА ПАПКУ НАЗАД?", ("cd ~", "cd ..", "pwd"), 2, ".. = папка на уровень выше"),
    ("Как узнать, В КАКОЙ папке я сейчас?", ("pwd", "wc", "sort"), 1, "pwd = показать текущий путь"),
    ("Что делает стрелка  >  (одна)?", ("Ищет слово", "ПЕРЕЗАПИСЫВАЕТ файл", "Удаляет папку"), 2, "> перезаписывает файл заново"),
    ("Что делают две стрелки  >> ?", ("ДОПИСЫВАЕТ в конец файла", "Сортирует", "Копирует"), 1, ">> сохраняет старое и дописывает снизу"),
    ("Что делает труба  |  между командами?", ("Стирает файл", "Передаёт результат вправо", "Выходит из игры"), 2, "| = конвейер: вывод левой → в правую"),
    ("Что делает флаг  -i  в команде grep?", ("Удаляет строки", "Не важен размер букв", "Сортирует числа"), 2, "-i = ignore case (a = A)"),
    ("Что делает флаг  -l  в команде wc?", ("Считает СТРОКИ", "Меняет цвет", "Копирует файл"), 1, "-l = lines (количество строк)"),
    ("Что делает флаг  -c  в grep или uniq?", ("Удаляет пробелы", "СЧИТАЕТ количество", "Выводит конец"), 2, "-c = count (посчитать)"),
    ("Зачем нужны двойные кавычки  \"...\" ?", ("Чтобы ускорить ПК", "Считать текст с пробелами 1 фразой", "Чтобы скрыть файл"), 2, "\"привет мир\" = одна строка"),
    ("Зачем нужна звёздочка  *  (*.txt)?", ("Умножение", "Заменяет любые символы", "Комментарий"), 2, "*.txt = все файлы на .txt"),
    ("Что делает  chmod +x script.sh ?", ("Удаляет скрипт", "Разрешает ЗАПУСК как программы", "Шифрует файл"), 2, "+x = execute (можно запускать)"),
    ("Какой порт по умолчанию у сайта (HTTPS)?", ("22", "80", "443"), 3, "HTTPS = 443, HTTP = 80, SSH = 22"),
    ("Какой порт по умолчанию у SSH?", ("22", "80", "3306"), 1, "SSH = 22"),
    ("Что означает знак  ~  в путях?", ("Корень диска", "Домашняя папка", "Временный файл"), 2, "~ = твоя домашняя папка"),
]


class HackerBlitz:
    def __init__(self) -> None:
        self.active = False
        self.combo = 0
        self.score = 0
        self.q: tuple[str, tuple[str, str, str], int, str] | None = None

    def start(self) -> list[str]:
        self.active = True
        self.combo = 0
        self.score = 0
        return ["=== BLITZ: просто вводи цифру 1, 2 или 3  (выход: stop) ==="] + self.next_q()

    def next_q(self) -> list[str]:
        self.q = random.choice(QUESTIONS)
        prompt, opts, _ci, _hint = self.q
        return [
            f"Вопрос [COMBO ×{max(1, self.combo)}]: {prompt}",
            f"  [1] {opts[0]}    [2] {opts[1]}    [3] {opts[2]}",
        ]

    def check(self, raw: str) -> tuple[bool, int, int, list[str]]:
        if not self.active or not self.q:
            return False, 0, 0, []
        ans = raw.strip().lower()
        if ans in ("blitz stop", "stop", "exit", "quit", "q"):
            self.active = False
            return True, 0, 0, [f"■ BLITZ завершён! Правильных ответов: {self.score}."]
        prompt, opts, correct_idx, hint = self.q
        ok = (ans == str(correct_idx)) or (ans == opts[correct_idx - 1].lower())
        if ok:
            self.combo += 1
            xp = 25 * min(4, self.combo)
            cr = 10
            self.score += 1
            return True, xp, cr, [f"✓ ВЕРНО! (+{xp} XP, +{cr} CR)  {hint}"] + self.next_q()
        self.combo = 0
        return False, 0, 0, [f"✗ Мимо! Ответ [{correct_idx}] {opts[correct_idx - 1]}  —  {hint}"] + self.next_q()
