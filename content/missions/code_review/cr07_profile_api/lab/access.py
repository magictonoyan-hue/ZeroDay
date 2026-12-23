def can_view_profile(actor_id: int, actor_role: str, target_id: int) -> bool:
    # BUG 1: IDOR — любой авторизованный видит чужой профиль!
    return actor_id > 0
