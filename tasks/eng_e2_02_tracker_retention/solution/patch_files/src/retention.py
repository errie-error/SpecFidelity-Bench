import math


def survivors(items, limit):
    if limit < 0:
        raise ValueError("limit")
    rows = list(items)
    groups = {}
    keep = set()
    for row in rows:
        if row.get("pinned"):
            keep.add(row["id"])
        else:
            groups.setdefault(row["run"], []).append(row)
    for group in groups.values():
        if limit == 0:
            continue
        newest = min(group, key=lambda r: (-r["step"], r["id"]))
        keep.add(newest["id"])
        others = [r for r in group if r is not newest]
        keep.update(r["id"] for r in sorted(others, key=_rank)[:limit - 1])
    return [r["id"] for r in rows if r["id"] in keep]


def _rank(row):
    score = row.get("score")
    valid = score is not None and math.isfinite(score)
    return (not valid, -score if valid else 0, -row["step"], row["id"])


class Checkpoints:
    def __init__(self):
        self._items = {}

    def add(self, key, run, step, score=None, pinned=False):
        if key in self._items:
            raise ValueError("duplicate artifact")
        self._items[key] = {
            "id": key,
            "run": run,
            "step": step,
            "score": score,
            "pinned": pinned,
        }

    def pin(self, key, enabled=True):
        self._items[key]["pinned"] = enabled

    def prune(self, limit, *, dry_run=False):
        keep = set(survivors(self._items.values(), limit))
        expired = [key for key in self._items if key not in keep]
        if not dry_run:
            for key in expired:
                del self._items[key]
        return expired
