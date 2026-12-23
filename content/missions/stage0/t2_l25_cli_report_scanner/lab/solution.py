from collections import Counter


def summarize_report(findings: list[dict]) -> dict:
    # TODO: верни {'total': ..., 'by_severity': {...}, 'status': 'PASS'|'FAIL'}
    return {'total': 0, 'by_severity': {}, 'status': 'PASS'}
