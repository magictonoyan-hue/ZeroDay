def render_text(text: str) -> str:
    # BUG 1: XSS — текст вставляется напрямую в HTML
    return f"<div>{text}</div>"
