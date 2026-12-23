FIELDS = ('summary', 'root_cause', 'iocs', 'remediation')


def validate_ir_report(report: dict) -> list[str]:
    return list(FIELDS)
