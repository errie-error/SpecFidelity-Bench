import math
from copy import deepcopy

from .archive import Archive
from .config import parse


def event(name, step, value):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("name")
    if type(step) is not int or step < 0:
        raise ValueError("step")
    if type(value) not in (float, int) or not math.isfinite(value):
        raise ValueError("value")
    return {"name": name.strip(), "step": step, "value": value}


class Recorder:
    """One independent stream per training run."""

    def __init__(self, options=None):
        self.settings = parse(options or {})
        self.archive = Archive()
        self._pending = []
        self.closed = False

    def log(self, name, step, value):
        if self.closed:
            raise RuntimeError("closed")
        point = event(name, step, value)
        self._pending.append(point)
        return True

    def pending(self):
        return deepcopy(self._pending)

    def close(self):
        if not self.closed:
            self.archive.commit(self._pending)
            self._pending.clear()
            self.closed = True
        return self.archive.count()

    def series(self, name):
        points = []
        for batch in self.archive.batches() + [self.pending()]:
            for item in batch:
                if item["name"] == name:
                    points.append((item["step"], item["value"]))
        return sorted(points, key=lambda point: point[0])
