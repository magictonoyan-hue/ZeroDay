def find_dupes(items: list[str]) -> list[str]:
    # BUG 2: O(n^2) через list.count()
    return sorted({x for x in items if items.count(x) > 1})
