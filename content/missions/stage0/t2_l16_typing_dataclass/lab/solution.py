from dataclasses import dataclass


@dataclass(frozen=True)
class IncidentEvent:
    host: str
    severity: str
    message: str

    def is_high(self) -> bool:
        # TODO: True для HIGH и CRITICAL (без учёта регистра)
        return False
