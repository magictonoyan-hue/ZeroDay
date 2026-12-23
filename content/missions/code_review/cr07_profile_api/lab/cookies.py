def build_session_cookie(sid: str) -> str:
    # BUG 2: отсутствуют HttpOnly, Secure, SameSite
    return f"sid={sid}"
