import json
from copy import deepcopy


_MISSING = object()


def _combine(base, ours, theirs):
    if ours == theirs or theirs == base:
        return ours
    if ours == base:
        return theirs
    if base is _MISSING:
        base = {}
    if not all(isinstance(v, dict) for v in (base, ours, theirs)):
        raise ValueError("conflict")
    result = {}
    for name in ours.keys() | theirs.keys():
        value = _combine(base.get(name, _MISSING), ours.get(name, _MISSING),
                         theirs.get(name, _MISSING))
        if value is not _MISSING:
            result[name] = value
    return result


def _identity(row):
    return row["path"], row.get("artifact", _MISSING)


class Index:
    def __init__(self, rows=()):
        self._rows = []
        self._heads = {}
        for row in rows:
            self.append(row)

    def append(self, row):
        row = deepcopy(row)
        heads = self._heads.setdefault(row["run"], {})
        if row["path"] is None:
            heads.pop(str(row["step"]), None)
        else:
            heads[str(row["step"])] = len(self._rows)
        self._rows.append(row)

    def put(self, run, step, path, **attrs):
        self.append(dict(attrs, run=run, step=step, path=path))

    def remove(self, run, step):
        self.put(run, step, None)

    def history(self, run):
        return deepcopy([row for row in self._rows if row["run"] == run])


    def lookup(self, run, step):
        offset = self._heads.get(run, {}).get(str(step))
        return deepcopy(self._rows[offset]) if offset is not None else None

    def active(self, run):
        steps = sorted(map(int, self._heads.get(run, {})))
        return [self.lookup(run, step) for step in steps]

    def latest(self, run):
        heads = self._heads.get(run)
        return self.lookup(run, max(map(int, heads))) if heads else None

    def _tips(self, cursor):
        # Unlike heads, a branch tip may be a deletion.
        tips = {}
        for offset in range(cursor, len(self._rows)):
            row = self._rows[offset]
            tips[row["run"], row["step"]] = offset
        return tips

    def changes(self, cursor):
        if type(cursor) is not int or not 0 <= cursor <= len(self._rows):
            raise ValueError("cursor")
        return [{"offset": i, "row": deepcopy(self._rows[i])}
                for i in sorted(self._tips(cursor).values())]

    def merge(self, base_text, incoming_text, *, fields=False):
        base = self.loads(base_text)
        remote = self.loads(incoming_text)
        cursor = len(base._rows)
        if self._rows[:cursor] != base._rows or remote._rows[:cursor] != base._rows:
            raise ValueError("base")

        local = self._tips(cursor)
        tips = remote._tips(cursor)
        accepted = set()
        reconciled = {}
        for key, offset in tips.items():
            theirs = remote._rows[offset]
            if key in local:
                ours = self._rows[local[key]]
                if ours["path"] is None or ours == theirs:
                    continue
                if theirs["path"] is not None:
                    ancestor = base.lookup(*key) if fields else None
                    if ancestor is None or not _identity(ancestor) == _identity(ours) == _identity(theirs):
                        raise ValueError("conflict")
                    merged = _combine(ancestor, ours, theirs)
                    if merged == ours:
                        continue
                    if merged != theirs:
                        reconciled[key] = merged
            accepted.add(key)

        start = len(self._rows)
        for row in remote._rows[cursor:]:
            key = row["run"], row["step"]
            if key in accepted:
                self.append(row)
                # Equal rows can recur: only the actual final occurrence gets a resolution.
                if key in reconciled and row is remote._rows[tips[key]]:
                    self.append(reconciled[key])
        return len(self._rows) - start

    def dumps(self, version=2):
        if type(version) is not int:
            raise ValueError("version")
        if version == 1:
            return json.dumps(self._rows, ensure_ascii=False)
        if version != 2:
            raise ValueError("version")
        return json.dumps({"version": 2, "rows": self._rows, "heads": self._heads},
                          ensure_ascii=False)

    @classmethod
    def loads(cls, text):
        obj = json.loads(text)
        if isinstance(obj, list):
            return cls(obj)
        version = obj.get("version")
        if type(version) is not int or version != 2:
            raise ValueError("version")
        return cls(obj["rows"])
