"""Ordered, JSON-compatible access records for local operators."""
import json
from collections import Counter
from copy import deepcopy


class Journal:
    def __init__(self):
        self._rows = []

    def append(self, now, tenant, route, decision, outcome, *, batch_id=None):
        row = {
            "time": now,
            "tenant": tenant,
            "model": route.model,
            "first": route.providers[0],
            "charged": decision.charged,
            "left": decision.left,
            "status": outcome.status if outcome else 429,
            "attempts": [list(a) for a in outcome.attempts] if outcome else [],
        }
        if batch_id is not None:
            row["batch_id"] = batch_id
        self._rows.append(row)

    def rows(self, tenant=None):
        return [
            deepcopy(row) for row in self._rows
            if tenant is None or row["tenant"] == tenant
        ]

    def export(self):
        return "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n"
            for row in self._rows
        )

    def summary(self, since=0):
        counts = Counter()
        for row in self._rows:
            if row["time"] >= since:
                counts[row["status"]] += 1
        return dict(counts)
