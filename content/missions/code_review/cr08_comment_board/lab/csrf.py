def check_csrf(expected: str, got: str) -> bool:
    # BUG 3: сравнение через == и пропускает пустые строки
    return expected == got
