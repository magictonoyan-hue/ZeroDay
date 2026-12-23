def validate_port(port: int) -> bool:
    # BUG 3: не проверяет верхнюю/нижнюю границу
    return isinstance(port, int)
