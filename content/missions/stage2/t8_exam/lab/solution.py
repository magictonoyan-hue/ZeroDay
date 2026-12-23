import hashlib, hmac


def accept_signed_packet(key: bytes, msg: bytes, nonce: bytes, sig: str, seen_nonces: set[bytes]) -> bool:
    # TODO: проверь nonce и HMAC(key, nonce + msg)
    return False
