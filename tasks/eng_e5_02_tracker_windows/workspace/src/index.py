import json
from copy import deepcopy


class Index:
    """Local checkpoint journal. Each put supersedes the previous location."""

    def __init__(self, rows=()):
        self._rows = []
        for row in rows:
            self.append(row)

    def append(self, row):
        self._rows.append(deepcopy(row))

    def put(self, run, step, path, **attrs):
        self.append(dict(attrs, run=run, step=step, path=path))

    def remove(self, run, step):
        self.put(run, step, None)

    def history(self, run):
        return deepcopy([row for row in self._rows if row["run"] == run])

    def lookup(self, run, step):
        for row in reversed(self._rows):
            if row["run"] == run and row["step"] == step:
                return deepcopy(row) if row["path"] is not None else None
        return None

    def active(self, run):
        by_step = {}
        for row in self.history(run):
            by_step[row["step"]] = row
        return [row for _, row in sorted(by_step.items()) if row["path"] is not None]

    def latest(self, run):
        rows = self.active(run)
        return rows[-1] if rows else None

    def dumps(self, version=1):
        if version != 1:
            raise ValueError("version")
        return json.dumps(self._rows, ensure_ascii=False)

    @classmethod
    def loads(cls, text):
        return cls(json.loads(text))
