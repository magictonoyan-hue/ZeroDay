from urllib.parse import urlparse


def is_safe_fetch_url(url: str, allowed_hosts: set[str]) -> bool:
    # TODO: проверь scheme == 'https' и hostname в allowlist
    return False
