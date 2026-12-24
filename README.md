<div align="center">

<img src="assets/logo/zero_day_logo_256.png" alt="ZERO-DAY PROTOCOL Logo" width="148" />

# ⚡ ZERO-DAY PROTOCOL
### *Zero-to-Master Cybersecurity & Programming Simulator (`ATX-OS`)*

**Нативная HD 2D-игра (`1280×720`, Pygame) и виртуальная операционная система, которая ведёт человека с полного нуля до практического уровня программирования и кибербезопасности.**  
Никакой «магической симуляции взлома» — **283 уникальные миссии**, реальный код, настоящие автотесты `verify.py`, **5 живых районов ночного города** с GTA-управлением, **22-главный сюжет** и офлайн-наставник **VEX**.

<p>
  <a href="https://github.com/magictonoyan-hue/ZeroDay/releases/latest">
    <img src="https://img.shields.io/badge/Release-v9.0-00f59b?style=for-the-badge&labelColor=070a0f" alt="Release v9.0" />
  </a>
  <a href="#-скачать-готовую-игру">
    <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-00d2ff?style=for-the-badge&labelColor=070a0f" alt="Platforms" />
  </a>
  <a href="#-программа-обучения-283-уникальные-миссии">
    <img src="https://img.shields.io/badge/Missions-283%20Unique-ffb800?style=for-the-badge&labelColor=070a0f" alt="283 Missions" />
  </a>
  <a href="#-офлайн-наставник-vex-sqlite-fts5-rag">
    <img src="https://img.shields.io/badge/Mentor-Offline%20RAG%20(FTS5)-00f59b?style=for-the-badge&labelColor=070a0f" alt="Offline RAG" />
  </a>
  <a href="#-адаптивная-сложность">
    <img src="https://img.shields.io/badge/Lang-RU%20%7C%20EN-ff3366?style=for-the-badge&labelColor=070a0f" alt="Languages" />
  </a>
</p>

<p>
  <a href="#-скачать-готовую-игру"><b>📥 Скачать</b></a> •
  <a href="#-скриншоты-из-игры"><b>📸 Скриншоты</b></a> •
  <a href="#-что-внутри-игры"><b>🚀 Что внутри</b></a> •
  <a href="#-примеры-уроков-и-команд"><b>💻 Примеры</b></a> •
  <a href="#-как-это-применяется-в-реальной-жизни"><b>🌍 Карьера</b></a> •
  <a href="#-программа-обучения-283-уникальные-миссии"><b>🗺️ Программа</b></a> •
  <a href="#-запуск-из-исходников"><b>🛠️ Запуск</b></a>
</p>

</div>

---

## 📥 Скачать готовую игру

Выбирай свою ОС и скачивай установщик со страницы [**GitHub Releases (`v9.0`)**](https://github.com/magictonoyan-hue/ZeroDay/releases/latest):

| Платформа | Файл установщика | Как запустить |
|---|---|---|
| 🐧 **Linux** | `ZeroDayProtocol-Linux-Setup.run` | `chmod +x` и запустить — распакует игру и создаст ярлык |
| 🪟 **Windows** | `ZeroDayProtocol-Windows-Setup.exe` | Запустить мастер установки — создаст ярлык на рабочем столе |
| 🍎 **macOS** | `ZeroDayProtocol-macOS.dmg` | Открыть `.dmg` и перетащить в `Applications` |

> 💡 **100% автономно:** игра не требует интернета, видеокарты (GPU), подписок или API-ключей. Все сохранения, SQLite-база прогресса, `~/lab/` и `~/my_toolkit/` хранятся локально на вашем компьютере.

---

## 📸 Скриншоты из игры

| | |
|---|---|
| ![Title Screen](assets/screenshots/title_screen.png) | ![Room View](assets/screenshots/room_view.png) |
| **Главный экран** — `1280×720` *Terminal Noir*, мгновенное переключение `RU \| EN` | **Живая комната** — дождь за окном, спрайт оператора, неоновый кот, стикеры ачивок |
| ![City Street](assets/screenshots/city_street.png) | ![ATX-OS Desktop](assets/screenshots/atx_desktop.png) |
| **Город `Neo-District`** — 5 районов, 22 персонажа, 4 машины в реальном масштабе, `CAFE 0x` | **Рабочий стол `ATX-OS`** — плавающие окна, иконки, `Terminal`, `Editor`, `NetMap` |

| |
|---|
| ![Split-View Mission](assets/screenshots/atx_mission_split.png) |
| **Split-View обучение** — слева живой терминал с пайпами и `verify.py`, справа пошаговый `Mission Guide` |

---

## 🚀 Что внутри игры

| Система | Как работает | Как открыть / команда |
|---|---|---|
| **🌃 Город `Neo-District` (GTA-режим)** | **5 связанных районов** (`NEON ROW`, `CYBER PLAZA`, `BLACK DOCKS`, `NIGHT MARKET`, `ROOFTOP SECTOR`), **22 персонажа** (18 NPC + 4 босса), **4 машины** в реальном масштабе (`1:1` к росту человека) с торможением и стоп-сигналами, **6-кадровый walk-cycle**, живой бой (`F`/`Space`/ЛКМ, уклон `C`/ПКМ с циановыми шлейфами) и **6 уличных миссий** | Кнопка `▸ Улица [G]` в комнате |
| **☕ Кафе `CAFE 0x`, Барбер и Магазин** | Интерактивное меню кофе (`Эспрессо`, `Нео-Латте`, `Холодный Матча`, `Двойной Zero-Shot`), барбершоп `BARBER` (смена стиля и цвета), `24/7 MART` и кибер-клиника `ZERO_DOC` | `[E]` рядом со зданием или NPC |
| **🎵 `ATX-Radio` (8 треков)** | Synthwave, Late Night Lo-Fi, **2 Old-School Boom-Bap (Rap)**, Deep Focus, Neon Drift, Rooftop Chill и автоматический `Red Alert` во время live-атаки | `music 1..8` / `music next` / `music vol 0..100` |
| **⚔️ Живая атака (Red vs Blue)** | Волны пакетов летят по `NetMap` в реальном времени, падает `UPTIME %`, защита командой `block <ip>` или кликом по `FIREWALL` | `attack` в `Terminal` |
| **📖 Сюжет (`PROTOCOL: ZERO`)** | **22 главы (4 акта)** с перепиской (**VEX**, **SOC-KIRA**, **GHOST_0x**), репутацией, развилками и **3 концовками** (`GREY PHANTOM`, `IRON GUARDIAN`, `ARCHITECT OF ZERO`) | `story` / окно `ATX-Mail` |
| **🕵️ Офлайн `VEX` (SQLite FTS5 RAG)** | **1 219 чанков** базы знаний автоматически индексируются на чистой БД за ~0.5 с; поиск `< 1 ms`, без интернета и без LLM | `ask chmod` / окно `VEX Notes` |
| **🔧 Эмулятор bash (`shell_emu.py`)** | Настоящие пайпы `\|`, редиректы `>` / `>>`, **`$(...)`**, **циклы `for ... in ...; do ...; done`**, **`xargs -n / -I`**, `grep`, `awk`, `sed`, `wc`, `sort`, `uniq -c`, `cut`, `sha256sum`, `diff` | Везде в `Terminal` |
| **🌐 Многомашинная сеть (HTB-стиль)** | **6 виртуальных хостов** (`gateway`, `web`, `api`, `db`, `vault.lab`, `rival.lab`) с флагами + опциональный `docker_lab/docker-compose.yml` (3 контейнера) | `netscan` / `ssh rival.lab` |
| **📦 Экспорт GitHub-портфолио** | Собирает **30 проектов** (Capstone + Code Review + Ethical Hacking) с автотестами `verify.py` и `README.md` в `~/ZeroDay_Portfolio/` | `export` |
| **🛒 `ATX-Shop`, ачивки и `Daily Quest`** | Покупка 2/3 мониторов, неонового кота-питомца, лампы и цвета худи за `CR`; **7 ачивок-стикеров** на стене комнаты; **7 рангов**, `Ctrl+K` палитра команд | `shop` / `achievements` / `stats` / `daily` |

---

## 💻 Примеры уроков и команд

### 1. 🐧 Linux, пайпы, подстановка команд и циклы (`Terminal`)
```bash
# Найти все IP в логе, посчитать топ атакующих
cat auth.log | grep "Failed password" | awk '{print $11}' | sort | uniq -c | sort -rn | head -n 5

# Подстановка команд $() и циклы for прямо в игровом терминале
echo "Файлов в папке: $(ls | wc -l)"
for f in *.txt; do sha256sum $f; done

# Конвейер через xargs
ls | xargs -n 1 echo
```

### 2. 🐍 Python и автопроверка (`Code IDE` → `verify.py`)
Каждая практическая задача создаёт изолированную папку `~/lab/<mission_id>/` с настоящими файлами и проверяется реальными автотестами:
```python
# Пример: безопасная параметризация SQL-запроса (Этап 4 / 7)
def get_user(conn, username: str):
    cur = conn.execute("SELECT id, role FROM users WHERE username = ?", (username,))
    return cur.fetchone()
```

### 3. 🌐 Многомашинная сеть и уличная ветка мести
```bash
netscan                 # Найти 6 живых хостов 10.10.0.0/24 (включая rival.lab и vault.lab)
ssh rival.lab           # Подключиться к узлу 10.10.0.55 после стычки с KAI
cat flag.txt            # -> FLAG{neo_district_revenge_closed}
```

### 4. 🕵️ Офлайн-наставник `VEX` (без LLM)
```bash
ask chmod               # Мгновенный ответ из SQLite FTS5 с примерами
ask sql injection       # Объяснение атаки + как закрыть её параметризацией
```

---

## 🎯 Адаптивная сложность

Режим переключается в любой момент прямо в `ATX-OS`:

| Режим | Теория и подсказки | Проверки и данные | Множитель XP |
|---|---|---|---:|
| 🟢 **Zero / Beginner** | Подробно «на пальцах», чек-лист, 5 подсказок от `VEX` | Чистые логи, понятный разбор ошибок на русском | `×1.0` |
| 🟡 **Bachelor / Standard** | Короткая выжимка, 2 подсказки | Реалистичные данные с небольшим шумом | `×1.35` |
| 🔴 **Master / Zero-Day** | Без подсказок и чек-листов | Жёсткие edge cases, проверка безопасности и грязные данные (`5 000+` строк) | `×1.75` |

---

## 🌍 Как это применяется в реальной жизни

Прогресс по **4 карьерным трекам** считается автоматически:

| Профессия | Ключевые этапы | Реальные рабочие задачи |
|---|---|---|
| **SOC Analyst (Blue Team)** | `1, 6, 10, 12` | Разбор `auth.log`/PCAP, поиск IOC, реагирование на атаки, отчёты по инцидентам |
| **Python / Backend Dev** | `1, 2, 3, 4, 7` | API, SQL, обработка ошибок, чтение чужого кода, исправление багов в `Code Review` |
| **AppSec Engineer** | `2, 4, 7, 8, 13` | Поиск SQLi/XSS/IDOR/CSRF, аутентификация, криптография и безопасные патчи |
| **DevSecOps / Cloud Security** | `1, 4, 6, 11` | Linux, контейнеры Docker, сеть, контроль прав и автоматизация проверок |

---

## 🗺️ Программа обучения (283 уникальные миссии)

Все **283 миссии** загружаются через `MissionLoader`, каждая уникальна, с теорией (`zero` / `bachelor` / `master`), папкой `lab/` и собственным автотестом `verify.py`:

| # | Этап | Миссий | Статус |
|---|---|---:|---|
| 1 | 🐧 Цифровая грамотность, Linux и терминал | `16` | ✅ 16 / 16 |
| 2 | 🐍 Python с нуля до уверенного разработчика | `26` | ✅ 26 / 26 |
| 3 | 🧮 Алгоритмы, структуры данных и дискретная математика | `21` | ✅ 21 / 21 |
| 4 | 🗄️ Git, инженерия и базы данных / SQL | `16` | ✅ 16 / 16 |
| 5 | ⚙️ Архитектура ОС и системное программирование на C | `21` | ✅ 21 / 21 |
| 6 | 🌐 Компьютерные сети и анализ трафика | `21` | ✅ 21 / 21 |
| 7 | 🔥 Веб-разработка и AppSec: Red & Blue | `26` | ✅ 26 / 26 |
| 8 | 🔐 Прикладная и математическая криптография | `21` | ✅ 21 / 21 |
| 9 | 🧩 Реверс-инжиниринг и бинарная эксплуатация | `21` | ✅ 21 / 21 |
| 10 | 🦠 Анализ вредоносного ПО (Malware Analysis) | `16` | ✅ 16 / 16 |
| 11 | ☁️ Cloud, Docker/Kubernetes и DevSecOps | `16` | ✅ 16 / 16 |
| 12 | 🕵️ DFIR, SIEM, Threat Modeling и магистерская защита | `16` | ✅ 16 / 16 |
| 13 | 🛡️ Red Team / Ethical Hacking (защитные практики) | `16` | ✅ 16 / 16 |
| 14 | 🚀 Capstone: HTTP API, бинарный PCAP, CTF-арена и Docker-стенд | `4` | ✅ 4 / 4 |
| 15 | 🧩 Code Review & Debugging (многофайловые мини-репозитории) | `14` | ✅ 14 / 14 |
| 16 | 🧪 Ethical Hacking Lab (практические аудиты в песочнице) | `12` | ✅ 12 / 12 |

---

## 🧠 Офлайн-наставник `VEX` (SQLite FTS5 RAG)

Вместо тяжёлых нейросетей и платных API в игру встроен быстрый локальный поисковый движок `app/core/rag_engine.py`:
- Автоматически индексирует **1 219 фрагментов** при первом запуске на чистой БД (~0.5 секунды).
- Покрывает теорию уроков, глоссарий, шпаргалки инструментов, типовые ошибки Python/bash/C и словарь синонимов (`aliases.json`).
- Работает мгновенно на любом ПК без GPU и без интернета.

---

## 🧱 Архитектура проекта

```text
zero_day_protocol/
├── main.py / main_pygame.py      # Единая точка входа (нативный HD Pygame 1280×720)
├── game/                         # Игровой движок, музыка (8 треков), графика и сцены
│   └── scenes/
│       ├── title_scene.py        # Главный экран
│       ├── room_scene.py         # Живая комната оператора
│       ├── city_scene.py         # 5-районный Neo-District (GTA-режим, 22 NPC, 4 машины, CAFE 0x)
│       └── desktop_scene.py      # Виртуальный рабочий стол ATX-OS (окна, Terminal, Editor, NetMap)
├── app/core/                     # Общее ядро: SQLite, RAG, MissionLoader, shell_emu, story_arc, virtual_net
├── content/                      # 16 этапов / 283 уникальные миссии с lab/ и verify.py
├── assets/                       # Лого, комната, персонажи, 5 фонов районов, 4 машины, 8 WAV-треков
├── docker_lab/                   # Опциональный 3-контейнерный Docker Compose стенд
└── build/ & .github/workflows/   # Кроссплатформенная сборка (Linux / Windows / macOS)
```

---

## 🛠️ Запуск из исходников

```bash
git clone https://github.com/magictonoyan-hue/ZeroDay.git
cd ZeroDay
pip install -r requirements.txt
python3 main.py
```

*(Обе команды — `python3 main.py` и `python3 main_pygame.py` — запускают актуальный нативный HD Pygame-клиент.)*
