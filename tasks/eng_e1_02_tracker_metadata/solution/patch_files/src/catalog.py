from copy import deepcopy


def search(rows, filters):
    selected = []
    for row in rows:
        merged = {}
        for source in ("defaults", "env", "labels"):
            merged.update(row.get(source, {}))
        if all(_match(merged.get(key), want) for key, want in filters.items()):
            selected.append(row["id"])
    return selected


def _match(value, want):
    if want is None:
        return value is None
    if value is None:
        return False
    choices = want if isinstance(want, list) else [want]
    return any(value.strip().casefold() == s.strip().casefold() for s in choices)


class Catalog:
    """Append-only registry. Freeze project defaults at submission time."""

    def __init__(self, defaults=None):
        self.defaults = deepcopy(defaults or {})
        self._runs = {}

    def submit(self, run, labels=None, env=None):
        if run in self._runs:
            raise ValueError("duplicate run")
        row = {
            "id": run,
            "defaults": self.defaults,
            "env": env or {},
            "labels": labels or {},
        }
        self._runs[run] = deepcopy(row)

    def get(self, run):
        return deepcopy(self._runs[run])

    def select(self, **filters):
        return search(self._runs.values(), filters)
