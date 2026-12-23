def release_gate(non_root: bool, read_only: bool, critical_cves: int, signed: bool) -> dict:
    return {'deploy': False, 'blockers': []}
