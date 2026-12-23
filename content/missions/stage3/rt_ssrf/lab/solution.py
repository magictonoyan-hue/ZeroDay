BLOCKED = {'127.0.0.1', 'localhost', '169.254.169.254'}


def is_allowed_target(host: str, allowlist: set[str]) -> bool:
    # TODO: защитная проверка allowlist против SSRF
    return False
