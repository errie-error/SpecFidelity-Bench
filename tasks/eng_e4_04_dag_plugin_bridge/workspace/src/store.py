"""Portable JSON checkpoints. One entry per settled job."""
from copy import deepcopy
import json


class Journal:
    def __init__(self, snapshot=None):
        self.rows = []
        self.index = {}
        if snapshot is not None:
            data = json.loads(snapshot)
            if data["version"] != 1:
                raise ValueError("version")
            for row in data["rows"]:
                self.append(**row)

    def append(self, node, state, value, attempts):
        if node in self.index:
            raise ValueError("duplicate result")
        row = dict(node=node, state=state, value=deepcopy(value), attempts=attempts)
        self.rows.append(row)
        self.index[node] = row

    def inputs(self, names):
        return {name: deepcopy(self.index[name]["value"]) for name in names}

    def states(self):
        return {row["node"]: row["state"] for row in self.rows}

    def dump(self):
        data = {"version": 1, "rows": self.rows}
        return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
