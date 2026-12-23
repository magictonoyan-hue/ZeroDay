def safe_link(url: str) -> bool:
    # BUG 2: пропускает javascript: ссылки
    return bool(url)
