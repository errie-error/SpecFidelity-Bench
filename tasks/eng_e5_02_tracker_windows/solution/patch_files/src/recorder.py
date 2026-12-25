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
        self._current = None
        self.closed = False

    def _seal(self):
        if self._pending:
            if self.settings.lateness:
                self.archive.publish(self._current, self._pending)
            else:
                self.archive.commit(self._pending)
            self._pending.clear()

    def log(self, name, step, value):
        if self.closed:
            raise RuntimeError("closed")
        point = event(name, step, value)

        width = self.settings.window
        if width:
            bucket = step // width
            if self._current is not None and bucket < self._current:
                return self._correct([point])
            if bucket != self._current:
                self._seal()
                self._current = bucket
            self._pending = [p for p in self._pending
                             if (p["step"], p["name"]) != (step, point["name"])]
        self._pending.append(point)
        if width:
            self._pending.sort(key=lambda p: (p["step"], p["name"]))
        return True

    def correct(self, changes):
        if self.closed:
            raise RuntimeError("closed")
        if not self.settings.lateness:
            raise RuntimeError("corrections disabled")
        points = []
        for change in changes:
            value = change.get("value")
            point = event(change["name"], change["step"], 0 if value is None else value)
            point["value"] = value
            if "from" in change:
                point["from"] = event(**change["from"])
            points.append(point)
        return self._correct(points)

    def _correct(self, points):
        width = self.settings.window
        winners = {}
        buckets = set()
        for point in points:
            winners[point["step"], point["name"]] = point
            buckets.add(point["step"] // width)
            if "from" in point:
                buckets.add(point["from"]["step"] // width)

        # Even shadowed changes must lie within the horizon.
        before = {}
        for bucket in buckets:
            if self._current is None or not self._current - self.settings.lateness <= bucket <= self._current:
                return False
            events = self._pending if bucket == self._current else self.archive.window_events(bucket)
            before.update({(p["step"], p["name"]): p for p in events})

        sources = set()
        moves = {}
        for dest, point in winners.items():
            if "from" not in point:
                continue
            guard = point["from"]
            src = guard["step"], guard["name"]
            if src in sources or src not in before or before[src]["value"] != guard["value"]:
                return False
            sources.add(src)
            moves[dest] = src
        if any(dest in before and dest not in sources for dest in moves):
            return False

        # Read all payloads from the pre-batch image, even for cycles.
        after = {key: p for key, p in before.items() if key not in sources and key not in winners}
        for dest, point in winners.items():
            if dest in moves:
                after[dest] = dict(step=dest[0], name=dest[1], value=before[moves[dest]]["value"])
            elif point["value"] is not None:
                after[dest] = point
        groups = {bucket: [] for bucket in buckets}
        for key in sorted(after):
            groups[key[0] // width].append(after[key])
        for bucket in sorted(groups):
            events = groups[bucket]
            if bucket == self._current:
                self._pending = events
            else:
                self.archive.publish(bucket, events)
        return True

    def pending(self):
        return deepcopy(self._pending)

    def close(self):
        if not self.closed:
            self._seal()
            self.closed = True
        return self.archive.count()

    def series(self, name):
        points = []
        for batch in self.archive.batches() + [self.pending()]:
            for item in batch:
                if item["name"] == name:
                    points.append((item["step"], item["value"]))
        return sorted(points, key=lambda point: point[0])
