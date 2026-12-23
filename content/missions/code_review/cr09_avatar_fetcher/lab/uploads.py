def allow_ext(filename: str) -> bool:
    # BUG 3: разрешает любые файлы включая .php/.sh
    return bool(filename)
