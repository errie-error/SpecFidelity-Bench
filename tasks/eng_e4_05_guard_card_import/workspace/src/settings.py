from dataclasses import dataclass


def natural(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(name)
    return value


@dataclass(frozen=True)
class Settings:
    limit: int
    limits: dict

    def cap(self, team):
        return self.limits.get(team, self.limit)


def configure(data):
    limit = natural(data.get("limit", 10), "limit")
    limits = {
        team: natural(value, "limits")
        for team, value in data.get("limits", {}).items()
    }
    return Settings(limit, limits)
