ROLES = {
    'viewer': {'read'},
    'editor': {'read', 'write'},
    'admin': {'read', 'write', 'delete'},
}


def has_permission(role: str, action: str) -> bool:
    # TODO: проверь разрешение роли
    return False
