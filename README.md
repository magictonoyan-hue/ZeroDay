<div align="center">

<img src="assets/logo/zero_day_logo_256.png" alt="ZERO-DAY PROTOCOL Logo" width="140" />

# ⚡ ZERO-DAY PROTOCOL
### *Zero-to-Master Cybersecurity & Programming Simulator (`ATX-OS`)*

**Нативная 2D-игра и виртуальная операционная система, которая ведёт с полного нуля до практического уровня программирования и кибербезопасности.**  
Никакой «магической симуляции взлома» — **283 уникальные миссии**: 253 урока, 4 живых Capstone-проекта, 14 `Code Review` репозиториев и 12 `Ethical Hacking` лабораторий с офлайн-наставником **VEX**.

<p>
  <a href="https://github.com/magictonoyan-hue/ZeroDay/releases/latest">
    <img src="https://img.shields.io/badge/Release-v8.5-00f59b?style=for-the-badge&labelColor=070a0f" alt="Release v8.5" />
  </a>
  <a href="#-скачать-готовую-игру">
    <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-00d2ff?style=for-the-badge&labelColor=070a0f" alt="Platforms" />
  </a>
  <a href="#-программа-обучения-257-уроков-и-capstone">
    <img src="https://img.shields.io/badge/Lessons-283%20Unique-ffb800?style=for-the-badge&labelColor=070a0f" alt="283 Lessons" />
  </a>
  <a href="#-примеры-уроков-и-живых-задач">
    <img src="https://img.shields.io/badge/Mentor-Offline%20RAG%20(FTS5)-00f59b?style=for-the-badge&labelColor=070a0f" alt="Offline RAG" />
  </a>
  <a href="#-как-это-применяется-в-реальной-жизни">
    <img src="https://img.shields.io/badge/Lang-RU%20%7C%20EN-ff3366?style=for-the-badge&labelColor=070a0f" alt="Languages" />
  </a>
</p>

<p>
  <a href="#-скачать-готовую-игру"><b>📥 Скачать</b></a> •
  <a href="#-реальные-скриншоты-из-игры"><b>📸 Скриншоты</b></a> •
  <a href="#-примеры-уроков-и-живых-задач"><b>💻 Примеры</b></a> •
  <a href="#-как-это-применяется-в-реальной-жизни"><b>🌍 Реальная жизнь</b></a> •
  <a href="#-программа-обучения-257-уроков-и-capstone"><b>🗺️ Программа</b></a>
</p>

</div>

---

## 📥 Скачать готовую игру

Выбирай свою ОС и скачивай установщик со страницы [**GitHub Releases**](https://github.com/magictonoyan-hue/ZeroDay/releases/latest):

| Платформа | Файл установщика | Как запустить |
| :--- | :--- | :--- |
| 🐧 **Linux** | `ZeroDayProtocol-Linux-Setup.run` | `chmod +x ZeroDayProtocol-Linux-Setup.run && ./ZeroDayProtocol-Linux-Setup.run` |
| 🪟 **Windows** | `ZeroDayProtocol-Windows-Setup.exe` | Запусти установщик — ярлык с логотипом появится на рабочем столе |
| 🍎 **macOS** | `ZeroDayProtocol-macOS.dmg` | Открой образ и перетащи **ZeroDayProtocol** в папку `Applications` |

> 💡 **100% автономно:** игра не требует интернета, GPU или API-ключей. Все сохранения, прогресс и код хранятся локально в SQLite.

---

## 📸 Реальные скриншоты из игры

<table>
  <tr>
    <td width="50%" align="center">
      <img src="assets/screenshots/title_screen.png" alt="Title Screen" /><br/>
      <sub><b>Главный экран</b> — HD 1280×720, Terminal Noir, смена языка <code>RU | EN</code></sub>
    </td>
    <td width="50%" align="center">
      <img src="assets/screenshots/room_view.png" alt="Living Room View" /><br/>
      <sub><b>Живая комната</b> — дождь, серверная стойка, персонаж, кофе и энергия</sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img src="assets/screenshots/atx_desktop.png" alt="ATX-OS Desktop" /><br/>
      <sub><b>Рабочий стол <code>ATX-OS</code></b> — настоящие иконки, окна и терминал</sub>
    </td>
    <td width="50%" align="center">
      <img src="assets/screenshots/atx_mission_split.png" alt="Mission Split View" /><br/>
      <sub><b>Split-View обучение</b> — слева живой терминал, справа пошаговый Guide</sub>
    </td>
  </tr>
</table>

---

## 🔥 Что нового в `v3.1` (нативный HD-клиент `ATX-OS`)

| Система | Что делает | Команда в терминале `ATX-OS` |
| :--- | :--- | :--- |
| **🎨 Terminal Noir HD UI** | Glow-кнопки с анимацией, 7 векторных иконок, стеклянные окна без просвечивания | Автоматически при запуске |
| **✍️ Полноценный `Editor`** | Клик-курсор, `←/→/↑/↓`, `Ctrl+Z` (Undo), `Tab`, скролл H/V, `Ctrl+S` и кнопка **`▶ Run`** (`python3` / `gcc`) | `start 254` / `start 258` |
| **📖 4-вкладочный `Mission Guide`** | Вкладки **`Шаг` \| `Теория` \| `Пример` \| `Жизнь`** — виден весь урок рядом с кодом | Открывается с любой миссией |
| **🎲 Анти-зазубривание (Экзамены)** | Свежий `seed` для всех 13 этапов + **мини-интервью** с проверкой и сохранением XP в SQLite | `exam 6` → `answer <val>` → `interview <txt>` |
| **🧪 Реальный компилятор и утилиты** | Автодетект и запуск реальных `gcc` (ASan/UBSan), `tshark`, `openssl`, `sqlite3`, `git` с fallback | `tools` |
| **🌧️ «Грязные» данные** | `messy_auth.log` (5 000 строк + non-UTF-8), `messy_events.jsonl` (битый JSON), `messy_users.csv` (BOM/дубли) | `dirty auth\|jsonl\|csv` → `dirty check <val>` |
| **🎯 Карьерные треки** | Точный `%` готовности по ролям: **SOC Analyst**, **Python/Backend**, **AppSec**, **DevSecOps** | `career` |
| **☕ Система `Focus` и сложность** | При `Focus >= 80%` бонус **`×1.15 XP`**, при `< 45%` — мягкое напоминание о кофе; режимы `zero/bachelor/master` | `difficulty bachelor` |
| **⚔️ Живая атака (Red vs Blue)** | Красные импульсы на `NetMap`, живые волны атак, падающий **`UPTIME %`**, блокировка кликом по `FIREWALL` или командой | `attack` → `block <ip>` |
| **🕵️ Мгновенный `VEX` в терминале** | Поиск по локальному `SQLite FTS5` RAG прямо из строки терминала (`< 1 ms`, без интернета) | `ask chmod` |
| **📦 Экспорт GitHub-портфолио** | Собирает **30 Capstone/CR/EH проектов** с `verify.py` и `README.md` в `~/ZeroDay_Portfolio/` | `export` |
| **🏆 Достижения и живые стикеры** | 7 ачивок с тост-уведомлением и светящимися наклейками на стене в `RoomScene` | `achievements` |
| **🎧 Процедурный эмбиент дождя** | Мягкий шум дождя и звуки тревоги/клавиатуры/успеха (чистый Python) | `sound on\|off\|rain` |
| **⌨️ Палитра команд (`Ctrl+K` / `F1`)** | Мгновенный запуск любого окна, атаки, экспорта портфолио, треков и звука | `Ctrl+K` или `F1` |
| **📊 Ранг, статистика и `Daily Quest`** | 7 рангов (`Newbie` → `Zero-Day Master`) + ежедневное задание с наградой `+300 XP` | `stats` / `daily` / `daily claim` |
| **📖 Сюжетная арка (`PROTOCOL: ZERO`)** | **22 главы (4 акта)** с перепиской (**VEX**, **SOC-KIRA**, **GHOST_0x**), репутацией и **3 концовками** | `story` / окно `ATX-Mail` |
| **🎵 Саундтрек `ATX-Radio` (5 треков)** | Synthwave, Lo-Fi, **Old-School Boom-Bap (Rap 90 BPM)**, Cyber Ambient, авто-`Red Alert` при атаке | `music 1..5` / `music vol 0..100` |
| **🎨 Нарисованная комната и персонаж** | Полноценный PNG-фон *Terminal Noir* + прозрачный PNG-спрайт оператора, дождь, кот, стикеры | В `RoomScene` |
| **🛒 Магазин апгрейдов (`ATX-Shop`)** | Трата `CR` на 2/3 монитора, **неонового кота-питомца**, тёплую лампу и цвет худи | `shop` / `buy <id>` / `outfit` |
| **🌐 Многомашинная сеть (HTB-стиль)** | 6 виртуальных хостов (`gateway`, `web`, `api`, `db`, `vault.lab`, `rival.lab`) с флагами | `netscan` / `ssh vault.lab` |
| **🌃 Улица `Neo-District` (GTA-режим)** | Свободный 2D-променад (`WASD`, бег `Shift`, вход `E`, удар `F/Space/LMB`, уклон `C/RMB`), миникарта, трафик, `BARBER`, `24/7 MART`, бой с `KAI` и ветка мести в `rival.lab` | Кнопка `▸ Улица [G]` в комнате |
| **🔧 Пайпы в эмуляторе bash** | Настоящие `\|`, `>`, `>>`, `grep`, `wc`, `head`, `tail`, `sort`, `uniq -c`, `cut`, `awk`, `sed`, `sha256sum`, `diff` | Везде в `Terminal` |

---

## 💻 Примеры уроков и живых задач

### 1. 🐧 Linux и терминал (`start 01` → `verify`)
```text
atx@zero-day:~$ missions
[01] Что такое файл, папка и путь             [READY]  +100 XP
[02] Навигация: pwd, ls, cd                   [READY]  +120 XP
...
atx@zero-day:~/lab/m01$ ls -la
notes/   welcome.txt

atx@zero-day:~/lab/m01$ cat welcome.txt
FLAG{first_step_into_terminal}

atx@zero-day:~/lab/m01$ verify
[PASS] Отлично! Все проверки пройдены (+100 XP, +50 CR)
```

### 2. 🐍 Python + анализ логов безопасности (Этап 2)
```python
from collections import Counter

# Найти IP-адреса с >= 5 неудачными попытками входа в auth.log
failed = [
    line.split("from ")[1].split()[0]
    for line in open("auth.log")
    if "Failed password" in line
]
attackers = [ip for ip, count in Counter(failed).items() if count >= 5]
print("Blocked:", attackers)
```

### 3. 🗄️ SQL и защита от SQL-инъекций (Этап 4)
```python
# Безопасно: данные передаются отдельно от текста SQL-запроса
def get_user_role(con, username: str):
    row = con.execute(
        "SELECT role FROM users WHERE name = ?", (username,)
    ).fetchone()
    return row[0] if row else None
```

### 4. 🌐 Живой HTTP API (`Capstone 1: cap01_secure_api`)
`verify.py` **сам запускает сервер игрока** на `127.0.0.1` и отправляет настоящие HTTP-запросы, проверяя `/health`, выдачу пользователя, заголовок `X-Content-Type-Options: nosniff` и устойчивость к SQLi (`' OR '1'='1` → `404`).

### 5. 📡 Бинарный разбор настоящего `traffic.pcap` (`Capstone 2`)
```python
import struct
from pathlib import Path

data = Path("traffic.pcap").read_bytes()
pos, packets = 24, 0
while pos + 16 <= len(data):
    _, _, incl_len, _ = struct.unpack_from("<IIII", data, pos)
    pos += 16 + incl_len
    packets += 1
print("Packets captured:", packets)
```

### 6. 🧠 Офлайн-наставник `VEX` (Local RAG, без интернета и LLM)
```text
[VEX // SQLite FTS5 • 0.3 ms]
Ошибка: KeyError: 'user'
Почему произошло: обращение к ключу, которого нет в словаре.
Как исправить: используй data.get('user', 'guest') или проверь 'user' in data.
Подсказка (1/5): выведи доступные ключи через print(data.keys()).
```

---

## 🌍 Как это применяется в реальной жизни

| Профессия / роль | Какие навыки из игры используются каждый день |
| :--- | :--- |
| 🛡️ **SOC-аналитик / Blue Team** | Разбор `auth.log` и `access.log`, поиск аномалий и сканирования портов, корреляция событий, правила **Sigma**, метрики TP/FP/FN, триаж алертов и `Incident Report`. |
| 🐍 **Python / Backend-разработчик** | Типизация и `dataclass`, `CSV`/`JSON`/`SQLite`, логирование, тестирование, профилирование (`O(n)` vs `O(n²)`), `asyncio`, чистая архитектура и безопасные HTTP API. |
| 🔥 **AppSec-инженер** | Параметризация SQL, экранирование HTML, `CSP`, `HttpOnly/SameSite/Secure`, CSRF/OAuth `state`, проверка `JWT`, защита от `IDOR`, `SSRF` и `Path Traversal`, SAST/SCA. |
| ☁️ **DevSecOps / Cloud Security** | Hardening `Dockerfile` (non-root, pinned tags, `cap_drop: ALL`, `read_only: true`), секреты в Vault/KMS, Kubernetes `NetworkPolicy` и `RBAC`, SBOM и подпись артефактов. |
| 🕵️ **DFIR / Malware Analyst** | Сохранение улик (`SHA-256`, Chain of Custody), сборка таймлайна, статический триаж (`strings`, энтропия Шеннона, заголовки ELF/PE), YARA-логика, дефанг IoC и **MITRE ATT&CK**. |

---

## 🗺️ Программа обучения (283 миссии: 16 этапов)

Полная карта в `content/roadmap.json` охватывает **16 треков** — все **283 миссии уникальны**, с теорией (`zero` / `bachelor` / `master`), диаграммой, словарём, `lab/` и собственным автотестом `verify.py`:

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
| 14 | 🚀 **Capstone: свой HTTP API, бинарный PCAP, CTF-арена и Docker-стенд** | ✅ **4 / 4** |
| 15 | 🧩 **Code Review & Debugging (14 многофайловых мини-репозиториев)** | ✅ **14 / 14** |
| 16 | 🕵️ **Ethical Hacking Lab (12 практических аудитов Recon/Web/JWT/Privesc)** | ✅ **12 / 12** |

---

## 🎚️ Адаптивная сложность (переключается в любой момент)

| Режим | Теория и подсказки | Проверки и данные | Множитель XP |
| :--- | :--- | :--- | :-: |
| **🟢 Zero / Beginner** | Подробно «на пальцах», чек-лист, 5 подсказок от `VEX` | Чистые логи, разбор ошибок на русском | `×1.0` |
| **🟡 Bachelor / Standard** | Короткая выжимка, 2 подсказки | Реалистичные данные с шумом | `×1.35` |
| **🔴 Master / Zero-Day** | Без подсказок и чек-листов | Жёсткие edge cases, проверка безопасности и скорости | `×1.75` |

---

## 🛠️ Запуск из исходников

```bash
git clone https://github.com/magictonoyan-hue/ZeroDay.git
cd ZeroDay
pip install -r requirements.txt

# 1. Игровой HD-клиент 1280×720 (Pygame — рекомендуемый)
python3 main_pygame.py

# 2. Полная десктопная станция (PySide6 / Qt6)
python3 main.py
```

Кроссплатформенная сборка для **Linux, Windows и macOS** описана в [**`BUILD.md`**](BUILD.md) и автоматизирована через `.github/workflows/build-all.yml`.

---

<div align="center">

### ⭐ Нравится проект?
Поставь звезду репозиторию — это очень помогает развитию **ZERO-DAY PROTOCOL**!

*Сделано для тех, кто хочет по-настоящему понимать, как работают код, системы и кибербезопасность.*

</div>
