import json
from collections import Counter
from copy import deepcopy



def _mask(value):
    if isinstance(value, list):
        return [_mask(item) for item in value]
    if not isinstance(value, dict):
        return value
    result = {}
    for key, item in value.items():
        name = key.strip().casefold()
        private = name in {"author", "caption"} or name.endswith("_memo")
        result[key] = "[隐藏]" if private else _mask(item)
    return result


def event(job, choice):
    """Build an independent snapshot for the local activity pane."""
    valid = ("listed", "sample") if choice.allowed else ("listed", "limit", "unlisted")
    if type(choice.allowed) is not bool or not isinstance(choice.reason, str) or choice.reason not in valid:
        raise ValueError("decision")
    if choice.key is None:
        if choice.reason == "listed":
            raise ValueError("source")
    elif (choice.reason not in ("listed", "limit")
          or not isinstance(choice.key, str) or not choice.key.strip()):
        raise ValueError("source")
    return {
        "ticket": job.ticket,
        "team": job.team,
        "tool": job.tool,
        "allowed": choice.allowed,
        "reason": choice.reason,
        "key": choice.key,
        "notes": deepcopy(job.notes) if choice.allowed else _mask(job.notes),
    }


class Journal:
    def __init__(self):
        self._rows = []

    def record(self, job, choice):
        row = event(job, choice)
        if not choice.allowed:
            for old in self._rows:
                if not old["allowed"] and (old["team"], old["ticket"]) == (job.team, job.ticket):
                    if row != old:
                        raise ValueError("conflict")
                    return deepcopy(old)
        self._rows.append(row)
        return deepcopy(row)

    def rows(self, *, team=None):
        return [
            deepcopy(row) for row in self._rows
            if team is None or row["team"] == team
        ]

    def counts(self, *, team=None):
        return dict(Counter(row["reason"] for row in self.rows(team=team)))

    def lines(self):
        return "\n".join(
            json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            for row in self._rows
        )
