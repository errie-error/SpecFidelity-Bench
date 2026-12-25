from copy import deepcopy


class Archive:
    """Store detached training batches for final reporting."""

    def __init__(self):
        self._batches = []
        self._latest = {}
        self._publications = []

    def commit(self, events):
        if events:
            self._batches.append(deepcopy(events))

    def publish(self, number, events):
        previous = self._latest.get(number, {"revision": 0, "events": []})
        if previous["events"] == events:
            return
        update = {"window": number, "revision": previous["revision"] + 1,
                  "events": deepcopy(events)}
        # Keep even an empty revision so a restore continues the same sequence.
        self._latest[number] = update
        self._publications.append(update)

    def publications(self):
        return deepcopy(self._publications)

    def window_events(self, number):
        return deepcopy(self._latest.get(number, {}).get("events", []))

    def _active(self):
        yield from self._batches
        for number in sorted(self._latest):
            events = self._latest[number]["events"]
            if events:
                yield events

    def batches(self):
        return deepcopy(list(self._active()))

    def count(self):
        return sum(map(len, self._active()))

    def summaries(self):
        result = []
        for batch in self._active():
            groups = {}
            for p in batch:
                groups.setdefault(p["name"], []).append(p)
            for name, points in sorted(groups.items()):
                result.append({
                    "name": name,
                    "count": len(points),
                    "last": points[-1]["value"],
                    "mean": sum(p["value"] for p in points) / len(points),
                })
        return result
