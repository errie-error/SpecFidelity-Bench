from copy import deepcopy


def search(rows, filters):
    """Return matching run IDs in submission order."""
    selected = []
    for row in rows:
        labels = row.get("labels", {})
        if all(labels.get(k) == v for k, v in filters.items()):
            selected.append(row["id"])
    return selected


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
