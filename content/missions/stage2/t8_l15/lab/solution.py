import hashlib


def derive_password_key(password: str, salt: bytes, iterations: int = 100_000) -> str:
    # TODO: PBKDF2-HMAC-SHA256 -> hex
    return ''
