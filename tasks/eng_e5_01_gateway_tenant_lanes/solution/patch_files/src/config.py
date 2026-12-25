"""Configuration boundary for the in-process gateway."""
from dataclasses import dataclass, field


DEFAULT = {
    "routes": {
        "chat": ["atlas", "swift"],
        "code": ["forge", "atlas"],
        "mini": ["swift"],
    },
    "aliases": {"default": "chat", "fast": "mini"},
    "capacity": 12,
    "refill": 2,
}


@dataclass(frozen=True)
class Settings:
    routes: dict[str, tuple[str, ...]]
    aliases: dict[str, str]
    capacity: int
    refill: int
    lanes: dict = field(default_factory=dict)


def name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("name")
    return value.strip()


def number(value, minimum):
    if type(value) is not int or value < minimum:
        raise ValueError("limit")
    return value


def load(raw=None):
    data = DEFAULT if raw is None else raw
    routes = {}
    for model, providers in data["routes"].items():
        if isinstance(providers, str):
            providers = [providers]
        if not isinstance(providers, list) or not providers:
            raise ValueError("providers")
        routes[name(model)] = tuple(dict.fromkeys(name(p) for p in providers))

    aliases = {}
    for alias, target in data.get("aliases", {}).items():
        alias, target = name(alias), name(target)
        if target not in routes or alias in routes:
            raise ValueError("alias")
        aliases[alias] = target
    lanes = {}
    for tenant, rules in data.get("lanes", {}).items():
        lane = {}
        for model, rule in rules.items():
            preferred = rule["first"]
            if model not in routes or preferred not in routes[model]:
                raise ValueError("lane")
            lane[model] = {"first": preferred, "weight": number(rule.get("weight", 1), 1)}
        lanes[tenant] = lane
    return Settings(
        routes, aliases,
        number(data.get("capacity", 10), 1),
        number(data.get("refill", 1), 0), lanes,
    )


def dump(settings):
    data = {
        "routes": {m: list(ps) for m, ps in settings.routes.items()},
        "aliases": dict(settings.aliases),
        "capacity": settings.capacity,
        "refill": settings.refill,
    }
    if settings.lanes:
        data["lanes"] = {
            t: {m: dict(rule) for m, rule in rules.items()}
            for t, rules in settings.lanes.items()
        }
    return data
