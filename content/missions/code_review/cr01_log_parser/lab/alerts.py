def is_bruteforce(fail_count: int, threshold: int = 5) -> bool:
    # BUG 2: off-by-one — должно быть >= threshold
    return fail_count > threshold
