<div align="center">

<img src="assets/logo/zero_day_logo_256.png" alt="ZERO-DAY PROTOCOL Logo" width="140" />

# ⚡ ZERO-DAY PROTOCOL
### *Zero-to-Master Cybersecurity & Programming Simulator (`ATX-OS`)*

**Нативная HD 2D-игра (`1280×720`, Pygame) и виртуальная операционная система, которая ведёт с полного нуля до практического уровня программирования и кибербезопасности.**  
Никакой «магической симуляции взлома» — **283 уникальные миссии** (253 урока, 4 живых Capstone-проекта, 14 `Code Review` репозиториев и 12 `Ethical Hacking` лабораторий), **5 живых районов ночного города** с GTA-управлением и офлайн-наставник **VEX**.

<p>
  <a href="https://github.com/magictonoyan-hue/ZeroDay/releases/latest">
    <img src="https://img.shields.io/badge/Release-v9.0-00f59b?style=for-the-badge&labelColor=070a0f" alt="Release v9.0" />
  </a>
  <a href="#-скачать-готовую-игру">
    <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-00d2ff?style=for-the-badge&labelColor=070a0f" alt="Platforms" />
  </a>
  <a href="#-программа-обучения-283-миссии">
    <img src="https://img.shields.io/badge/Missions-283%20Unique-ffb800?style=for-the-badge&labelColor=070a0f" alt="283 Missions" />
  </a>
  <a href="#-что-внутри">
    <img src="https://img.shields.io/badge/Mentor-Offline%20RAG%20(FTS5)-00f59b?style=for-the-badge&labelColor=070a0f" alt="Offline RAG" />
  </a>
  <a href="#-запуск-из-исходников">
    <img src="https://img.shields.io/badge/Lang-RU%20%7C%20EN-ff3366?style=for-the-badge&labelColor=070a0f" alt="Languages" />
  </a>
</p>

<p>
  <a href="#-скачать-готовую-игру"><b>📥 Скачать</b></a> •
  <a href="#-скриншоты-из-игры"><b>📸 Скриншоты</b></a> •
  <a href="#-что-внутри"><b>🚀 Что внутри</b></a> •
  <a href="#-программа-обучения-283-миссии"><b>🗺️ Программа</b></a> •
  <a href="#-запуск-из-исходников"><b>🛠️ Исходники</b></a>
</p>

</div>

---

## 📥 Скачать готовую игру

Выбирай свою ОС и скачивай установщик со страницы [**GitHub Releases (`v9.0`)**](https://github.com/magictonoyan-hue/ZeroDay/releases/latest):

| Платформа | Файл установщика | Как запустить |
|---|---|---|
| 🐧 **Linux** | `ZeroDayProtocol-Linux-Setup.run` | `chmod +x` и запустить — поставит игру и ярлык |
| 🪟 **Windows** | `ZeroDayProtocol-Windows-Setup.exe` | Запустить мастер установки — создаст ярлык на рабочем столе |
| 🍎 **macOS** | `ZeroDayProtocol-macOS.dmg` | Открыть `.dmg` и перетащить в `Applications` |

> 💡 **100% автономно:** игра не требует интернета, GPU или API-ключей. Прогресс, SQLite-база и `~/lab/` хранятся локально на ПК.

---

## 📸 Скриншоты из игры

| | |
|---|---|
| ![Title Screen](assets/screenshots/title_screen.png) | ![Room View](assets/screenshots/room_view.png) |
| **Главный экран** — `1280×720` Terminal Noir, `RU \| EN` | **Живая комната** — дождь, спрайт оператора, стикеры, кот |
| ![City Street](assets/screenshots/city_street.png) | ![ATX-OS Desktop](assets/screenshots/atx_desktop.png) |
| **Город `Neo-District`** — 5 районов, 22 NPC, 4 машины, `CAFE 0x` | **Рабочий стол `ATX-OS`** — окна, иконки, `Terminal`, `Editor` |

| |
|---|
| ![Split-View Mission](assets/screenshots/atx_mission_split.png) |
| **Split-View обучение** — слева терминал с реальными пайпами и `verify.py`, справа пошаговый `Guide` |

---

## 🚀 Что внутри

| Система | Что реально работает | Как открыть |
|---|---|---|
| **🌃 Город `Neo-District` (GTA-режим)** | **5 районов** (`NEON ROW`, `CYBER PLAZA`, `BLACK DOCKS`, `NIGHT MARKET`, `ROOFTOP SECTOR`), **22 персонажа** (18 NPC + 4 босса), **4 машины** в реальном масштабе с торможением и стоп-сигналами, **6-кадровый walk-cycle**, живой бой (`F`/`Space`, уклон `C` с шлейфами), **6 уличных миссий** | Кнопка `▸ Улица [G]` в комнате |
| **☕ Кафе `CAFE 0x` и магазины** | Покупка кофе (`Эспрессо`, `Нео-Латте`, `Матча`, `Zero-Shot`), `BARBER` (смена стиля), `24/7 MART` и кибер-клиника `ZERO_DOC` | `[E]` у зданий на улице |
| **🎵 `ATX-Radio` (8 треков)** | Synthwave, Lo-Fi, **2 Old-School Boom-Bap (Rap)**, Cyber Ambient, Neon Drift, Rooftop Chill + авто-`Red Alert` при атаке | `music 1..8` / `music next` / `music vol 0..100` |
| **⚔️ Живая атака (Red vs Blue)** | Волны пакетов на `NetMap`, падение `UPTIME %`, защита `block <ip>` или кнопкой `FIREWALL` | `attack` в `Terminal` |
| **📖 Сюжет (`PROTOCOL: ZERO`)** | **22 главы (4 акта)** с перепиской (`VEX`, `SOC-KIRA`, `GHOST_0x`), репутацией и **3 концовками** | `story` / окно `ATX-Mail` |
| **🕵️ Офлайн `VEX` (RAG FTS5)** | **1 219 чанков** авто-индексируются на чистой БД за ~0.5 с (`< 1 ms` поиск, без LLM и интернета) | `ask chmod` / окно `VEX Notes` |
| **🔧 Эмулятор bash (`shell_emu.py`)** | `\|`, `>`, `>>`, `$(...)`, циклы `for ... in ...; do ...; done`, `xargs`, `grep`, `awk`, `sed`, `wc`, `sort`, `uniq -c`, `cut`, `sha256sum`, `diff` | Везде в `Terminal` |
| **🌐 Многомашинная сеть (HTB-стиль)** | **6 виртуальных хостов** (`gateway`, `web`, `api`, `db`, `vault.lab`, `rival.lab`) + опциональный `docker_lab/` | `netscan` / `ssh rival.lab` |
| **📦 Экспорт GitHub-портфолио** | Собирает **30 проектов** (Capstone + Code Review + Ethical Hacking) с `verify.py` и `README.md` в `~/ZeroDay_Portfolio/` | `export` |
| **🛒 `ATX-Shop`, ачивки и `Daily`** | Трата `CR` на 2/3 монитора, неонового кота и лампу; 7 ачивок-стикеров на стене; `stats`, `daily`, `Ctrl+K` | Окно `ATX-Shop` / `achievements` |

---

## 🗺️ Программа обучения (283 миссии)

Все **283 миссии** загружаются через `MissionLoader`, каждая уникальна, с теорией (`zero` / `bachelor` / `master`), `lab/` и собственным `verify.py`:

| # | Этап | Миссий |
|---|---|---|
| 1 | 🐧 Цифровая грамотность, Linux и терминал | `16` |
| 2 | 🐍 Python с нуля до уверенного разработчика | `26` |
| 3 | 🧮 Алгоритмы, структуры данных и дискретная математика | `21` |
| 4 | 🗄️ Git, инженерия и базы данных / SQL | `16` |
| 5 | ⚙️ Архитектура ОС и системное программирование на C | `21` |
| 6 | 🌐 Компьютерные сети и анализ трафика | `21` |
| 7 | 🔥 Веб-разработка и AppSec: Red & Blue | `26` |
| 8 | 🔐 Прикладная и математическая криптография | `21` |
| 9 | 🧩 Реверс-инжиниринг и бинарная эксплуатация | `21` |
| 10 | 🦠 Анализ вредоносного ПО (Malware Analysis) | `16` |
| 11 | ☁️ Cloud, Docker/Kubernetes и DevSecOps | `16` |
| 12 | 🕵️ DFIR, SIEM, Threat Modeling и магистерская защита | `16` |
| 13 | 🛡️ Red Team / Ethical Hacking (защитные практики) | `16` |
| 14 | 🚀 Capstone: HTTP API, бинарный PCAP, CTF-арена и Docker-стенд | `4` |
| 15 | 🧩 Code Review & Debugging (многофайловые мини-репозитории) | `14` |
| 16 | 🧪 Ethical Hacking Lab (практические аудиты в песочнице) | `12` |

---

## 🛠️ Запуск из исходников

```bash
git clone https://github.com/magictonoyan-hue/ZeroDay.git
cd ZeroDay
pip install -r requirements.txt
python3 main.py
```

*(Обе точки входа — `main.py` и `main_pygame.py` — запускают нативный HD Pygame-клиент.)*
