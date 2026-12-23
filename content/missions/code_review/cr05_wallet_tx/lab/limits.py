def within_daily_limit(amount: int, spent: int, limit: int = 1000) -> bool:
    # BUG: не учитывает уже потраченную сумму spent
    return amount <= limit
