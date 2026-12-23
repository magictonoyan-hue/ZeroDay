class AuditScope:
    def __init__(self, events: list[str], name: str):
        self.events = events
        self.name = name

    def __enter__(self):
        # TODO: добавь ENTER:{self.name}
        return self

    def __exit__(self, exc_type, exc, tb):
        # TODO: добавь EXIT:{self.name} и не подавляй исключения
        return False
