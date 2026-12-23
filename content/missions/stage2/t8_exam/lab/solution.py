import hashlib
import hmac


def sign_hmac(key: bytes, msg: bytes) -> str:
    # TODO: верни HMAC-SHA256 hex
    return ''


def verify_hmac(key: bytes, msg: bytes, sig: str) -> bool:
    # TODO: сравни через hmac.compare_digest
    return False
