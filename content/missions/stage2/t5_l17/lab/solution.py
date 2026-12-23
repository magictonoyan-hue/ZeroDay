from collections import deque


class BytePipe:
    def __init__(self):
        self._q = deque()

    def write(self, msg: str) -> None:
        pass

    def read(self):
        return None
