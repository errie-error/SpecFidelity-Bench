"""Values exchanged by the offline album simulator."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Job:
    ticket: str
    team: str
    tool: str
    album: str = "open"
    units: int = 1
    tick: int = 0
    notes: dict = field(default_factory=dict)

    def __post_init__(self):
        for name in ("ticket", "team", "tool", "album"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(name)
        if type(self.units) is not int or self.units <= 0:
            raise ValueError("units")
        if type(self.tick) is not int or self.tick < 0:
            raise ValueError("tick")


@dataclass(frozen=True)
class Rule:
    key: str
    team: str
    tool: str
    effect: str


@dataclass(frozen=True)
class Choice:
    allowed: bool
    reason: str
    key: str | None = None
