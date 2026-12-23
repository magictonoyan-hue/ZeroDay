def get_api_key(env: dict) -> str:
    # BUG 2: опасный fallback-ключ по умолчанию
    return env.get("API_KEY", "hardcoded-dev-secret-123")
