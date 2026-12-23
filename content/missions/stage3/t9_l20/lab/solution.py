KEYS = ('PIE', 'NX', 'CANARY', 'RELRO')


def hardening_score(flags: dict[str, bool]) -> dict:
    # TODO: верни {'score': int, 'missing': list[str]}
    return {'score': 0, 'missing': list(KEYS)}
