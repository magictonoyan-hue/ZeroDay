def parse_events(lines: list[str]) -> list[dict]:
    out = []
    for ln in lines:
        parts = dict(p.split("=", 1) for p in ln.split() if "=" in p)
        # BUG 1: падает с KeyError, если в строке нет user или status
        out.append({"user": parts["user"], "status": parts["status"], "token": parts.get("token", "")})
    return out
