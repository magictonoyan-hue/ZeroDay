class ChainedHashMap:
    def __init__(self, size: int = 8):
        self.size = size
        self.buckets = [[] for _ in range(size)]

    def _idx(self, key: str) -> int:
        return sum(ord(c) for c in key) % self.size

    def put(self, key: str, value) -> None:
        pass

    def get(self, key: str, default=None):
        return default
