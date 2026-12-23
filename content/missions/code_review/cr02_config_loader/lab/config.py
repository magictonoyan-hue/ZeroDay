def parse_value(raw: str):
    # BUG 1: eval() на внешнем значении!
    return eval(raw)
