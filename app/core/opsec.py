"""OPSEC Noise Score & Trace Analyzer for Arsenal/Terminal actions."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class OpsecScore:
    noise: int
    trace_note: str
    quiet_tip: str


def evaluate_command_opsec(cmd: str) -> OpsecScore:
    low = cmd.strip().lower()
    if "nmap" in low and ("-p-" in low or "-t4" in low or "-t5" in low):
        return OpsecScore(32, "IDS зафиксировал массовое сканирование портов.", "Используй точечные порты (`-p 80,443`) вместо `-p- -T4`.")
    if "sqlmap" in low and ("--level=5" in low or "--risk=3" in low or "--dump" in low):
        return OpsecScore(38, "WAF/SIEM записал серию агрессивных SQL-зондов.", "Сначала проверяй поведение вручную в Repeater и уменьши `--level`.")
    if "hydra" in low:
        return OpsecScore(40, "Многократные 401/Failed password сработали на Rate Limit.", "Для аудита используй минимальный словарь и согласованное окно тестов.")
    if "ffuf" in low or "gobuster" in low:
        return OpsecScore(22, "В Nginx access.log видны сотни запросов 404 подряд.", "Фильтруй словарь под стек приложения и снизь скорость запросов.")
    if "nmap" in low:
        return OpsecScore(12, "Единичные SYN/версионные запросы в сетевом логе.", "Точечный скан `-sV -p 80,443` даёт минимум шума.")
    if "tshark" in low or "tcpdump -r" in low or "strings" in low or "file" in low:
        return OpsecScore(1, "Офлайн-анализ локального артефакта — следов в сети нет.", "Отличный тихий подход: работай с копией дампа/файла.")
    if "grep" in low or "cat" in low or "ls" in low or "pwd" in low:
        return OpsecScore(1, "Локальное чтение в рабочей директории.", "Безопасно и незаметно для сети.")
    return OpsecScore(6, "Умеренная активность в учебном журнале.", "Старайся минимизировать лишние запросы и проверять гипотезы локально.")
