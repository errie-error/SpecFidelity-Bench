"""Portable JSON checkpoints. One entry per settled job."""
from copy import deepcopy
import json


def validate_undo(entry, node, attempt, retries):
    fields = {"node", "error"}
    if retries is not None:
        fields.update(("attempt", "retry"))
    if not isinstance(entry, dict) or set(entry) != fields or entry["node"] != node:
        raise ValueError("undo history")
    error = entry["error"]
    if error is not None and not isinstance(error, str):
        raise ValueError("undo history")
    if retries is not None:
        if type(entry["attempt"]) is not int or entry["attempt"] != attempt:
            raise ValueError("undo history")
        if type(entry["retry"]) is not bool:
            raise ValueError("undo history")
        if entry["retry"] and (error is None or attempt > retries):
            raise ValueError("undo history")


class Journal:
    def __init__(self, snapshot=None):
        self.undo = []
        self.rows = []
        self.index = {}
        if snapshot is not None:
            data = json.loads(snapshot)
            if type(data.get("version")) is not int or data["version"] not in (1, 2):
                raise ValueError("version")
            for row in data["rows"]:
                self.append(**row)
            if data["version"] == 2:
                self.undo = data["undo"]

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
        if self.undo:
            data.update(version=2, undo=self.undo)
        return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
