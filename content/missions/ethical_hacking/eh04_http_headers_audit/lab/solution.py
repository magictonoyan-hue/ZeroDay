REQ = ('strict-transport-security', 'content-security-policy', 'x-frame-options', 'x-content-type-options')


def missing_sec_headers(headers: dict[str, str]) -> list[str]:
    return list(REQ)
