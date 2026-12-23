from pathlib import Path


def is_safe_path(base_dir: str, rel_path: str) -> bool:
    # TODO: проверь, что (Path(base_dir) / rel_path).resolve() внутри Path(base_dir).resolve()
    return False
