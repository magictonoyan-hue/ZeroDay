#!/usr/bin/env python3
"""CLI generator for adding new modules and Docker labs to ZERO-DAY PROTOCOL."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MISSIONS_DIR = ROOT_DIR / "content" / "missions"
ROADMAP_FILE = ROOT_DIR / "content" / "roadmap.json"


def generate_module(
    module_id: str,
    title: str,
    stage: int,
    tier: int,
    number: int,
    language: str,
    kind: str,
    xp: int,
    use_docker: bool,
    docker_image: str,
) -> Path:
    stage_dir = MISSIONS_DIR / f"stage{tier}" / module_id
    lab_dir = stage_dir / "lab"
    lab_dir.mkdir(parents=True, exist_ok=True)

    mission_yaml = f"""id: {module_id}
number: {number}
tier: {tier}
stage: {stage}
title: "{title}"
summary: "Автосгенерированный модуль {module_id} (Ступень {tier}, Этап {stage})."
xp: {xp}
kind: {kind}
language: {language}
target_file: solution.{'sh' if language == 'bash' else ('c' if language == 'c' else ('sql' if language == 'sql' else 'py'))}
theory:
  zero: |
    Здесь размещается подробное объяснение темы «на пальцах» для новичков.
    Добавь примеры команд, аналогии из жизни и разбор частых ошибок.
  bachelor: |
    Краткое академическое описание концепции и требований к лабораторной работе.
  master: |
    Спецификация задачи с учётом граничных случаев, производительности и требований безопасности.
blocks:
  simple: |
    1. Объяснение простыми словами: зачем нужна эта тема и с чего начать.
  real_life: |
    3. Как это работает в реальной жизни: пошаговый сценарий из практики инженера.
  examples: |
    4. Пример применения: рабочая команда или фрагмент кода.
    Типичная ошибка новичка: опиши, что чаще всего ломает результат.
diagram: |
  [Входные данные] ---> [Твоё решение] ---> [verify.py]
goal:
  zero: |
    Опиши пошаговую цель модуля для новичка.
  bachelor: |
    Опиши стандартные критерии приёмки.
  master: |
    Опиши жёсткие критерии (edge cases + безопасность).
checklist:
  - "Изучи теорию и файлы в папке lab/"
  - "Реализуй решение в редакторе или терминале"
  - "Запусти verify.py и добейся зелёных тестов"
glossary:
  - term: "Лаборатория"
    def: "Изолированная папка или Docker-контейнер, где можно безопасно экспериментировать."
hints:
  - "Подсказка 1: проверь файлы в рабочей папке командой ls -la."
  - "Подсказка 2: сверь формат вывода с условием задачи."
  - "Подсказка 3: проверь граничные случаи (пустой файл, некорректные строки)."
starter_code: |
  # TODO: реализуй решение для {title}
docker:
  enabled: {'true' if use_docker else 'false'}
  image: "{docker_image or f'zdp/{module_id}:latest'}"
"""
    (stage_dir / "mission.yaml").write_text(mission_yaml, encoding="utf-8")
    (lab_dir / "README.txt").write_text(
        f"Лабораторная папка для модуля {module_id}: {title}\n", encoding="utf-8"
    )

    verify_py = '''#!/usr/bin/env python3
"""Auto-verification script for generated module."""
import json
import sys
from pathlib import Path


def main() -> int:
    workspace = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.cwd()
    difficulty = sys.argv[2] if len(sys.argv) > 2 else "zero"
    checks = []

    readme = workspace / "README.txt"
    checks.append({
        "name": "Рабочая папка инициализирована",
        "passed": readme.exists(),
        "message": "README.txt найден" if readme.exists() else "Не найден README.txt",
    })

    # TODO: добавь реальные проверки логики, производительности и безопасности для difficulty
    passed = all(c["passed"] for c in checks)
    score = sum(1 for c in checks if c["passed"])
    print(json.dumps({
        "passed": passed,
        "score": score,
        "max_score": len(checks),
        "checks": checks,
        "difficulty": difficulty,
    }, ensure_ascii=False))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
'''
    (stage_dir / "verify.py").write_text(verify_py, encoding="utf-8")

    if use_docker:
        img_name = docker_image or f"zdp/{module_id}:latest"
        dockerfile = """FROM python:3.12-slim

RUN useradd -m -s /bin/bash operator
WORKDIR /lab
COPY lab/ /lab/
RUN chown -R operator:operator /lab
USER operator

CMD ["/bin/bash"]
"""
        compose = f"""services:
  lab:
    build: .
    image: {img_name}
    container_name: zdp_{module_id}
    read_only: false
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    networks:
      - lab_net
    stdin_open: true
    tty: true

networks:
  lab_net:
    driver: bridge
    internal: true
"""
        (stage_dir / "Dockerfile").write_text(dockerfile, encoding="utf-8")
        (stage_dir / "docker-compose.yml").write_text(compose, encoding="utf-8")

    # Update roadmap.json if module already exists
    if ROADMAP_FILE.exists():
        roadmap = json.loads(ROADMAP_FILE.read_text(encoding="utf-8"))
        updated = False
        for t in roadmap.get("tiers", []):
            for s in t.get("stages", []):
                for m in s.get("modules", []):
                    if m.get("id") == module_id:
                        m["mission_path"] = f"stage{tier}/{module_id}"
                        updated = True
        if updated:
            ROADMAP_FILE.write_text(json.dumps(roadmap, ensure_ascii=False, indent=2), encoding="utf-8")

    return stage_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Генератор шаблонов миссий и Docker-лабораторий ZERO-DAY PROTOCOL")
    parser.add_argument("--module", required=True, help="ID модуля, например m19_ip_cidr_dns_http")
    parser.add_argument("--title", default="Новый модуль", help="Название модуля")
    parser.add_argument("--tier", type=int, default=1, help="Ступень (0-3)")
    parser.add_argument("--stage", type=int, default=3, help="Этап (1-8)")
    parser.add_argument("--number", type=int, default=99, help="Порядковый номер")
    parser.add_argument("--language", default="python", choices=["python", "bash", "c", "sql"])
    parser.add_argument("--kind", default="hybrid", choices=["terminal", "code", "hybrid", "docker", "exam"])
    parser.add_argument("--xp", type=int, default=200)
    parser.add_argument("--docker", action="store_true", help="Создать Dockerfile и docker-compose.yml")
    parser.add_argument("--image", default="", help="Имя Docker-образа")
    args = parser.parse_args()

    out = generate_module(
        module_id=args.module,
        title=args.title,
        stage=args.stage,
        tier=args.tier,
        number=args.number,
        language=args.language,
        kind=args.kind,
        xp=args.xp,
        use_docker=args.docker,
        docker_image=args.image,
    )
    print(f"✓ Модуль создан: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
