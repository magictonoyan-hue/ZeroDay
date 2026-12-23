BLOCKED = {'127.0.0.1', 'localhost', '169.254.169.254'}


def is_allowed_host(host: str, allowlist: set[str]) -> bool:
    return False
