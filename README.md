<div align="center">

<img src="assets/logo/zero_day_logo_256.png" alt="ZERO-DAY PROTOCOL Logo" width="140" />

# ⚡ ZERO-DAY PROTOCOL
### *Zero-to-Master Cybersecurity & Programming Simulator (`ATX-OS`)*

**Нативная 2D-игра и виртуальная операционная система, которая ведёт с полного нуля до уверенного уровня магистратуры по программированию и кибербезопасности.**  
Никакой «магической симуляции взлома» — только реальный код, команды терминала, логи, автопроверка `verify.py` и офлайн-наставник **VEX**.

<p>
  <a href="https://github.com/magictonoyan-hue/ZeroDay/releases/latest">
    <img src="https://img.shields.io/badge/Release-v2.0-00f59b?style=for-the-badge&labelColor=070a0f" alt="Release v2.0" />
  </a>
  <a href="#-скачать-готовую-игру">
    <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-00d2ff?style=for-the-badge&labelColor=070a0f" alt="Platforms" />
  </a>
  <a href="#-запуск-из-исходников">
    <img src="https://img.shields.io/badge/Python-3.11%2B-ffb800?style=for-the-badge&labelColor=070a0f" alt="Python" />
  </a>
  <a href="#-примеры-игрового-процесса">
    <img src="https://img.shields.io/badge/Mentor-Offline%20RAG%20(FTS5)-00f59b?style=for-the-badge&labelColor=070a0f" alt="Offline RAG" />
  </a>
  <a href="#-что-внутри">
    <img src="https://img.shields.io/badge/Lang-RU%20%7C%20EN-ff3366?style=for-the-badge&labelColor=070a0f" alt="Languages" />
  </a>
</p>

<p>
  <a href="#-скачать-готовую-игру"><b>📥 Скачать</b></a> •
  <a href="#-что-внутри"><b>🎮 Что внутри</b></a> •
  <a href="#-примеры-игрового-процесса"><b>💻 Примеры</b></a> •
  <a href="#-программа-обучения-12-этапов"><b>🗺️ Программа</b></a> •
  <a href="#-запуск-из-исходников"><b>🛠️ Исходники</b></a>
</p>

</div>

---

## 📥 Скачать готовую игру

Выбирай свою операционную систему и скачивай последний релиз со страницы [**GitHub Releases (`v2.0`)**](https://github.com/magictonoyan-hue/ZeroDay/releases/latest):

| Платформа | Файл установщика | Как запустить |
| :--- | :--- | :--- |
| 🐧 **Linux** | `ZeroDayProtocol-Linux-Setup.run` | `chmod +x ZeroDayProtocol-Linux-Setup.run && ./ZeroDayProtocol-Linux-Setup.run` |
| 🪟 **Windows** | `ZeroDayProtocol-Windows-Setup.exe` | Запусти установщик — ярлык с логотипом появится на рабочем столе |
| 🍎 **macOS** | `ZeroDayProtocol-macOS.dmg` | Открой образ и перетащи **ZeroDayProtocol** в папку `Applications` |

> 💡 **100% автономно:** игра не требует интернета, GPU или ключей API. Прогресс, код и сохранения лежат локально в стандартной папке пользователя вашей ОС (`SQLite`).

---

## 🎮 Что внутри

- 🌃 **Живая комната в стиле *Terminal Noir*** — персонаж, смена дня/ночи, дождь за окном, пар от кофе, индикаторы серверной стойки, показатели `Energy`, `Focus`, `Mood` и `Caffeine`.
- 🖥️ **Настоящий рабочий стол `ATX-OS` (HD `1280×720`)** — плавающие окна (`_ □ ×`), перетаскивание, изменение размера, панель задач, файловый менеджер, редактор кода и терминал на чистом Python (работает одинаково на Linux, Windows и macOS).
- 🧠 **Офлайн-наставник `VEX` (Local RAG)** — мгновенный поиск по **SQLite FTS5 + BM25** без LLM и интернета: объясняет `Traceback`, подсказывает команды и флаги, ведёт по шагам без слива готового ответа.
- 🌍 **Двуязычность `RU | EN`** — мгновенное переключение интерфейса, теории, глоссария и RAG-поиска на лету (код, команды и реальные ошибки остаются на английском).
- 🛡️ **Практическая кибербезопасность** — адаптер инструментов `Arsenal` (`nmap`, `sqlmap`, `tshark`, `ffuf`, `hydra`, `openssl`, `gdb`, `strace`, `iptables`, `curl`), встроенный `HTTP Repeater / Proxy`, карта сети `NetMap`, режим живой атаки **Red vs Blue**.
- 🕵️ **Продвинутые модули** — доска расследований `Evidence Board` (MITRE ATT&CK), `Detection Lab` (правила **Sigma**), `Threat Modeling` (**STRIDE**), `OSINT & Phishing Lab`, `Bounty Board` и собственная библиотека скриптов `~/my_toolkit/`.
- ♾️ **Бесконечный тренажёр (`Endless Labs`)** — процедурные задачи по логам, Python, SQL/SQLi, сетям/CIDR и криптографии.

---

## 💻 Примеры игрового процесса

### 1. Работа в терминале `ATX-OS` (как на настоящем Linux)
```text
atx@zero-day:~$ missions
[01] Что такое файл, папка и путь             [READY]  +100 XP
[02] Навигация: pwd, ls, cd                   [READY]  +120 XP
[03] Поиск в логах: cat, grep, find           [READY]  +150 XP
...

atx@zero-day:~/lab/m01$ start 01
> Открываю миссию M01 и компактный Guide справа...

atx@zero-day:~/lab/m01$ ls -la
notes/   welcome.txt

atx@zero-day:~/lab/m01$ cat welcome.txt
FLAG{first_step_into_terminal}

atx@zero-day:~/lab/m01$ verify
[PASS] Отлично! Все проверки пройдены (+100 XP, +50 CR)
```

### 2. Реальная задача по анализу безопасности (Python / Blue Team)
```python
# Миссия: найди IP-адрес, с которого было >= 5 неудачных попыток входа
from collections import Counter

failed = [
    line.split("from ")[1].split()[0]
    for line in open("auth.log")
    if "Failed password" in line
]
attackers = [ip for ip, count in Counter(failed).items() if count >= 5]
print("Blocked:", attackers)
```

### 3. Правило обнаружения в `Detection Lab (Sigma)`
```yaml
title: Potential SSH Brute Force
logsource:
  product: linux
  service: auth
detection:
  selection:
    event: "Failed password"
  condition: selection | count() > 5
```

### 4. Мгновенный разбор ошибки от `VEX` (без интернета и нейросетей)
```text
[VEX // Local RAG • 0.3 ms]
Ошибка: KeyError: 'user'
Почему это произошло: ты обращаешься к ключу, которого нет в словаре.
Как исправить: проверь наличие ключа или используй data.get('user', 'guest').
Подсказка (1/5): посмотри на ключи через print(data.keys()).
```

---

## 🗺️ Программа обучения (12 этапов)

Полная карта в `content/roadmap.json` охватывает **13 треков и 253 играбельных урока** (все с `mission.yaml`, `lab/` и автопроверкой `verify.py`):

| # | Этап | Готово |
| :-: | :--- | :-: |
| 1 | 🐧 Цифровая грамотность, Linux и терминал | ✅ **16 / 16** |
| 2 | 🐍 Python с нуля до уверенного разработчика | ✅ **26 / 26** |
| 3 | 🧮 Алгоритмы, структуры данных и дискретная математика | ✅ **21 / 21** |
| 4 | 🗄️ Git, инженерия и базы данных / SQL | ✅ **16 / 16** |
| 5 | ⚙️ Архитектура ОС и системное программирование на C | ✅ **21 / 21** |
| 6 | 🌐 Компьютерные сети и анализ трафика | ✅ **21 / 21** |
| 7 | 🔥 Веб-разработка и AppSec: Red & Blue | ✅ **26 / 26** |
| 8 | 🔐 Прикладная и математическая криптография | ✅ **21 / 21** |
| 9 | 🧩 Реверс-инжиниринг и бинарная эксплуатация | ✅ **21 / 21** |
| 10 | 🦠 Анализ вредоносного ПО (Malware Analysis) | ✅ **16 / 16** |
| 11 | ☁️ Cloud, Docker/Kubernetes и DevSecOps | ✅ **16 / 16** |
| 12 | 🕵️ DFIR, SIEM, Threat Modeling и магистерская защита | ✅ **16 / 16** |
| 13 | 🛡️ Red Team / Ethical Hacking (защитные практики) | ✅ **16 / 16** |

> 💡 **Примечание:** Этапы 1 и 2 полностью индивидуальны по каждому уроку; в этапах 3–13 сейчас используются профильные практические шаблоны (Python / SQLite SQL) по теме каждого этапа, которые можно постепенно заменять на расширенные стенды.

---

## 🎚️ Адаптивная сложность (переключается в любой момент)

| Режим | Теория и подсказки | Проверки и данные | Множитель XP |
| :--- | :--- | :--- | :-: |
| **🟢 Zero / Beginner** | Подробно «на пальцах», чек-лист, 5 подсказок от `VEX` | Чистые логи, разбор ошибок на русском | `×1.0` |
| **🟡 Bachelor / Standard** | Короткая выжимка, 2 подсказки | Реалистичные данные с шумом | `×1.35` |
| **🔴 Master / Zero-Day** | Без подсказок и чек-листов | Жёсткие edge cases, проверка безопасности и скорости | `×1.75` |

---

## 🛠️ Запуск из исходников

В проекте сохранены **два клиента**, использующих общее ядро (`app/core/`), базу SQLite и RAG-движок:

```bash
git clone https://github.com/magictonoyan-hue/ZeroDay.git
cd ZeroDay
pip install -r requirements.txt

# 1. Игровой HD-клиент 1280×720 (Pygame — рекомендуемый)
python3 main_pygame.py

# 2. Полная десктопная станция (PySide6 / Qt6)
python3 main.py
```

Сборка установщиков для **Linux, Windows и macOS** автоматизирована через GitHub Actions (`.github/workflows/build-all.yml`). Подробнее — в [**`BUILD.md`**](BUILD.md).

---

## 📂 Архитектура проекта

```text
ZeroDay/
├── main_pygame.py              # Точка входа: нативный HD-клиент (Pygame)
├── main.py                     # Точка входа: десктопная станция (PySide6 / Qt6)
├── game/                       # Игровой движок 60 FPS, спрайты, SFX и сцены
│   ├── engine.py               # Цикл рендера, переходы, частицы, CRT-эффект
│   └── scenes/                 # TitleScene, RoomScene, DesktopScene (ATX-OS)
├── app/
│   ├── core/                   # Общее ядро: SQLite, Local RAG, Shell-эмулятор, i18n
│   └── ui/                     # Модули PySide6: Arsenal, Sigma, STRIDE, OSINT, NetMap…
├── content/
│   ├── roadmap.json            # Полная карта обучения (13 треков, 253 карточки)
│   ├── glossary.json           # Двуязычный словарь терминов (RU / EN)
│   ├── error_solutions.json    # База разборов ошибок для VEX
│   └── missions/stage0/        # Готовые интерактивные миссии с verify.py
├── locales/                    # Локализация интерфейса (ru.json, en.json)
├── assets/logo/                # Фирменный логотип (SVG, PNG, ICO, ICNS)
├── build/                      # PyInstaller spec и конфиг Inno Setup
├── scripts/                    # Скрипты сборки и создания ярлыков
└── .github/workflows/          # Автосборка релизов Linux / Windows / macOS
```

---

<div align="center">

### ⭐ Нравится проект?
Поставь звезду репозиторию — это очень помогает развитию **ZERO-DAY PROTOCOL**!

*Сделано для тех, кто хочет по-настоящему понимать, как работают код, системы и кибербезопасность.*

</div>
