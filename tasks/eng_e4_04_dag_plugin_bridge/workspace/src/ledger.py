"""In-memory event projection for workers reporting asynchronously."""
from collections import Counter


class Ledger:
    targets = {
        "start": "running",
        "finish": "ok",
        "fail": "failed",
        "retry": "retry",
        "cancel": "cancelled",
    }

    def __init__(self, nodes):
        self.states = dict.fromkeys(nodes, "pending")
        self._events = {}

    def apply(self, key, node, event):
        if key in self._events:
            return self._events[key].copy()
        if node not in self.states:
            raise ValueError("NODE")
        if event not in self.targets:
            raise ValueError("EVENT")
        row = {
            "seq": len(self._events) + 1,
            "node": node,
            "event": event,
            "state": self.targets[event],
        }
        self.states[node] = row["state"]
        self._events[key] = row
        return row.copy()

    def since(self, seq):
        return [row.copy() for row in self._events.values() if row["seq"] > seq]

    def counts(self):
        return dict(Counter(self.states.values()))
