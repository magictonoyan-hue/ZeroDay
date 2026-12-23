def is_expired(age: float, ttl: float) -> bool:
    # BUG 3: ровно ttl ещё не истекло (должно быть age > ttl)
    return age >= ttl
