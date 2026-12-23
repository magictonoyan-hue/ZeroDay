# BUG 1: общий список между вызовами!
def add_tag(tag: str, bucket: list[str] = []) -> list[str]:
    bucket.append(tag)
    return bucket
