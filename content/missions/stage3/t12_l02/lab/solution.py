import hashlib, hmac


def verify_evidence(data: bytes, recorded_sha256: str) -> str:
    return 'TAMPERED'
