from dataclasses import dataclass


def natural(value, name):
    if type(value) is not int or value < 0:
        raise ValueError(name)
    return value


@dataclass(frozen=True)
class Settings:
    limit: int
    limits: dict

    span: int | None = None
    rates: dict | None = None
    reversal_tool: str | None = None
    pool_reversals: bool = False

    def cap(self, team):
        return self.limits.get(team, self.limit)


def configure(data):
    limit = natural(data.get("limit", 10), "limit")
    limits = {
        team: natural(value, "limits")
        for team, value in data.get("limits", {}).items()
    }

    if "window" not in data:
        return Settings(limit, limits)
    span = natural(data["window"], "window")
    if not span:
        raise ValueError("window")
    rates = data.get("rates", {})
    if not isinstance(rates, dict):
        raise ValueError("rates")
    rates = {k: natural(v, "rates") for k, v in rates.items()}
    tool = data.get("reversal_tool")
    if "reversal_tool" in data:
        if not isinstance(tool, str) or not tool.strip():
            raise ValueError("reversal_tool")
        tool = tool.strip()
    pooled = data.get("pool_reversals", False) if tool is not None else False
    if type(pooled) is not bool:
        raise ValueError("pool_reversals")
    return Settings(limit, limits, span, rates, tool, pooled)
