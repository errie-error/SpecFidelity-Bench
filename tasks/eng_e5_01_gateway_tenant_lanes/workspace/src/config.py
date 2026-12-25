"""Configuration boundary for the in-process gateway."""
from dataclasses import dataclass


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
    return Settings(
        routes, aliases,
        number(data.get("capacity", 10), 1),
        number(data.get("refill", 1), 0),
    )


def dump(settings):
    return {
        "routes": {m: list(ps) for m, ps in settings.routes.items()},
        "aliases": dict(settings.aliases),
        "capacity": settings.capacity,
        "refill": settings.refill,
    }
