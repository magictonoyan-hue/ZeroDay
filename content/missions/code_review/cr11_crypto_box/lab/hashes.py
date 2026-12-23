def allow_hash(alg: str) -> bool:
    # BUG 1: разрешает md5 и sha1
    return alg.lower() in {"md5", "sha1", "sha256"}
