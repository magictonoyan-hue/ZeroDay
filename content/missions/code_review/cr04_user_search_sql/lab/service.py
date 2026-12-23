def user_label(row) -> str:
    # BUG 3: падает если row is None
    return f"{row[0]}:{row[1]}"
