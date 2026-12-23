PATTERNS = ('pickle.loads', 'marshal.loads', 'eval(')


def find_unsafe_deser(code: str) -> list[str]:
    return []
