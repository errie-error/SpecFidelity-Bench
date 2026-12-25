"""Configuration boundary for the in-process gateway."""
from collections import Counter
from dataclasses import dataclass
from graphlib import TopologicalSorter
from itertools import product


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


def _legacy(raw):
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


def load(raw=None):
    if raw is None or "version" not in raw:
        return _legacy(raw)
    version = raw["version"]
    if type(version) is not int or version not in (1, 2):
        raise ValueError("version")
    if version == 1:
        return _legacy(raw)
    models = raw.get("models")
    limits = raw.get("limits", {})
    if not isinstance(models, list) or not isinstance(limits, dict):
        raise ValueError("schema")
    routes, aliases = {}, {}
    for item in models:
        if not isinstance(item, dict):
            raise ValueError("schema")
        model = name(item.get("id"))
        if model in routes:
            raise ValueError("duplicate")
        chain = item.get("chain")
        labels = item.get("aka", [])
        if not isinstance(chain, list) or not isinstance(labels, list):
            raise ValueError("schema")
        routes[model] = chain
        for label in labels:
            label = name(label)
            if label in aliases:
                raise ValueError("duplicate")
            aliases[label] = model
    return _legacy({"routes": routes, "aliases": aliases,
                    "capacity": limits.get("burst", 10),
                    "refill": limits.get("per_second", 1)})


def dump(settings):
    groups = {m: [] for m in settings.routes}
    for label, target in settings.aliases.items():
        groups[target].append(label)
    return {
        "version": 2,
        "models": [
            {"id": m, "chain": list(chain), "aka": sorted(groups[m])}
            for m, chain in settings.routes.items()
        ],
        "limits": {"burst": settings.capacity, "per_second": settings.refill},
    }


def migrate(raw, redirects, *, choices=None):
    base = load(raw)
    if not isinstance(redirects, list):
        raise ValueError("redirects")
    targets = {alias: {model} for alias, model in base.aliases.items()}
    for entry in redirects:
        if not isinstance(entry, dict):
            raise ValueError("redirect")
        source, target = name(entry.get("from")), name(entry.get("to"))
        targets.setdefault(source, set()).add(target)

    if choices is None:
        return dump(_resolve(base, targets))
    if not isinstance(choices, dict):
        raise ValueError("choices")
    menus = {}
    for key, options in choices.items():
        source = name(key)
        if source in menus or not isinstance(options, list) or not options:
            raise ValueError("choices")
        menus[source] = [name(option) for option in options]

    sources = sorted(menus)
    best_key = winner = None
    for ranks in product(*(range(len(menus[s])) for s in sources)):
        trial = targets.copy()
        for source, rank in zip(sources, ranks):
            trial[source] = targets.get(source, set()) | {menus[source][rank]}
        try:
            resolved = _resolve(base, trial)
        except ValueError:
            continue
        destinations = tuple(resolved.aliases[s] for s in sources)
        if any(n > 2 for n in Counter(destinations).values()):
            continue
        key = (sum(ranks), destinations)
        if best_key is None or key < best_key:
            best_key, winner = key, resolved
    if winner is None:
        raise ValueError("no feasible migration")
    return dump(winner)


def _resolve(base, targets):
    # A destination is a prerequisite of its old name. CycleError is a ValueError.
    final = {}
    for source in TopologicalSorter(targets).static_order():
        if source not in targets:
            if source not in base.routes:
                raise ValueError("unknown destination")
            final[source] = source
            continue
        ends = {final[target] for target in targets[source]}
        if len(ends) != 1:
            raise ValueError("ambiguous redirect")
        final[source] = ends.pop()

    routes = {}
    for model, chain in base.routes.items():
        destination = final.get(model, model)
        if chain != base.routes[destination]:
            raise ValueError("incompatible route")
        routes[destination] = chain
    aliases = {source: final[source] for source in targets}
    return Settings(routes, aliases, base.capacity, base.refill)
