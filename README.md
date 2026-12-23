# ZERO-DAY PROTOCOL: Zero-to-Master Edition (ATX-OS)

Нативная десктопная обучающая игра-симулятор на **Python + PySide6 (Qt6)** с тёмным киберпанк-интерфейсом, локальной базой данных **SQLite**, встроенным терминалом, редактором кода, системой автотестов `verify.py` и ИИ-наставником **VEX**.

Программа ведёт ученика **с полного нуля** (файлы, терминал Linux, Python) через **фундамент CS/сетей** и **инженерию безопасности** до **магистерской защиты** (4 ступени · 8 этапов · 48 модулей).

## Быстрый старт

### 1. Требования
- Python 3.11+ (проверено на Python 3.14)
- PySide6 6.6+
- PyYAML 6.0+
- (Опционально) Docker — для изолированных сетевых, веб- и бинарных лабораторий Ступеней 1–3.

### 2. Установка зависимостей
```bash
pip install -r requirements.txt
```

### 3. Запуск десктопного приложения
```bash
python3 main.py
```

После запуска:
1. В разделе **1. Roadmap** видна вся карта из 48 модулей (первые **12 модулей Ступени 0** полностью готовы к прохождению).
2. Выбери **M01: Что такое файл, папка и путь** и нажми **ОТКРЫТЬ**.
3. Переключись на **2. Theory & Glossary** для изучения теории и кликабельного словаря терминов.
4. Выполняй задания в **3. Lab / Terminal** и/или **4. Code IDE**, нажимай **RUN** и **ПРОВЕРИТЬ (`verify.py`)**.
5. Если возникнет ошибка — открой **5. Mentor (VEX)**, чтобы получить разбор traceback на русском языке и наводящие подсказки (без слива готового ответа).

## Режимы адаптивной сложности (переключаются в верхней панели)
- **Zero / Beginner (С нуля):** подробная теория, пошаговые чек-листы, 5 подсказок от VEX, разбор ошибок на русском.
- **Bachelor / Standard:** сжатая теория, 2 подсказки, реалистичные данные с шумом, множитель XP `×1.35`.
- **Master / Zero-Day:** без подсказок и чек-листов, строгие граничные тесты (edge cases), множитель XP `×1.75`.

## Структура проекта
```text
zero_day_protocol/
├── main.py                         # Точка входа (PySide6 + тема ATX-OS)
├── requirements.txt                # PySide6, PyYAML
├── README.md
├── tools/
│   └── gen_module.py               # CLI-генератор новых модулей и Docker-лабораторий
├── data/                           # Создаётся автоматически при запуске
│   ├── progress.db                 # SQLite: XP, ранги, прогресс, код, ошибки, чат VEX
│   └── workspace/                  # Изолированные рабочие папки миссий
├── app/
│   ├── config.py                   # Палитра ATX-OS, пресеты сложности, таблица рангов
│   ├── theme.py                    # QSS-стили тёмного интерфейса
│   ├── core/
│   │   ├── models.py               # Dataclasses моделей
│   │   ├── database.py             # Слой хранения SQLite
│   │   ├── mission_loader.py       # Загрузчик roadmap.json и YAML-миссий
│   │   ├── runner.py               # Исполнитель кода и verify.py
│   │   └── mentor.py               # ИИ-наставник VEX (ошибки + подсказки)
│   └── ui/
│       ├── main_window.py          # Главное окно ATX-OS
│       ├── roadmap_view.py         # Карта 4 ступени / 8 этапов / 48 модулей
│       ├── theory_view.py          # Теория + ASCII-схемы + словарь + чек-лист
│       ├── terminal_widget.py      # Реальный встроенный терминал (песочница workspace)
│       ├── code_editor.py          # IDE с подсветкой Python/C/Bash/SQL и нумерацией строк
│       └── mentor_widget.py        # Интерфейс чата с VEX
└── content/
    ├── roadmap.json                # Декларативный каталог всех 48 модулей
    └── missions/
        ├── stage0/                 # 12 готовых миссий (M01–M12)
        └── templates/
            └── docker_lab_template/# Базовый hardened Dockerfile и docker-compose.yml
```

## Добавление модулей и Docker-лабораторий (Ступени 1–3)

Используй встроенный CLI-генератор `tools/gen_module.py`:

```bash
python3 tools/gen_module.py \
  --module m19_ip_cidr_dns_http \
  --title "IP, CIDR, DNS и HTTP" \
  --tier 1 --stage 4 --number 19 \
  --language python --kind docker --xp 220 \
  --docker
```

Команда создаст `mission.yaml`, папку `lab/`, шаблон `verify.py`, а с флагом `--docker` — `Dockerfile` и `docker-compose.yml` с базовым hardening (`no-new-privileges`, `cap_drop: ALL`, non-root `operator`, внутренняя сеть), и автоматически свяжет модуль в `content/roadmap.json`.
