def allow_url(url: str, allowed_hosts: set[str]) -> bool:
    # BUG 1: SSRF — не проверяет схему и allowlist
    return True
