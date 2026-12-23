def format_event(ev: dict) -> str:
    # BUG 3: токен попадает в лог открытым текстом!
    return f"user={ev['user']} status={ev['status']} token={ev.get('token', '')}"
