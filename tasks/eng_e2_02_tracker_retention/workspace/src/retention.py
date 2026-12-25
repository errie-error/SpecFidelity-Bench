def survivors(items, limit):
    """IDs to keep on local disk."""
    if limit < 0:
        raise ValueError("limit")
    ranked = sorted(items, key=lambda item: -item["step"])
    return [item["id"] for item in ranked[:limit]]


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
