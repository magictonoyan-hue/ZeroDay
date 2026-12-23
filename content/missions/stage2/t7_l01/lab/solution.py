def requires_auth(path: str) -> bool:
    # TODO: default-deny (всё кроме health/login/static требует auth)
    return False
