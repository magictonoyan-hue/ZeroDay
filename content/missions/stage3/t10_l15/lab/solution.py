REQ = ('sha256', 'iocs', 'mitre', 'recommendations')


def missing_report_fields(report: dict) -> list[str]:
    # TODO: верни отсутствующие/пустые поля
    return list(REQ)
