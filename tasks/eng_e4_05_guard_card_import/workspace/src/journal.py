import json
from collections import Counter
from copy import deepcopy


def event(job, choice):
    """Build an independent snapshot for the local activity pane."""
    return {
        "ticket": job.ticket,
        "team": job.team,
        "tool": job.tool,
        "allowed": choice.allowed,
        "reason": choice.reason,
        "key": choice.key,
        "notes": deepcopy(job.notes),
    }


class Journal:
    def __init__(self):
        self._rows = []

    def record(self, job, choice):
        row = event(job, choice)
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
