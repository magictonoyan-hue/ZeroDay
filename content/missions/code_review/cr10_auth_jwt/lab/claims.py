def verify_claims(claims: dict, now: int, aud: str) -> bool:
    # BUG 2: не проверяет exp и aud
    return True
