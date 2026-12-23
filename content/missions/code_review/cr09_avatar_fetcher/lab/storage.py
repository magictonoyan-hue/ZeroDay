def safe_join(base_dir: str, rel_path: str) -> bool:
    # BUG 2: не защищает от ../ выхода из папки
    return True
