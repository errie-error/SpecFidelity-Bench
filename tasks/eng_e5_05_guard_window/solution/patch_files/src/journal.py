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

    def record(self, job, choice, *, meter=None):
        row = event(job, choice)
        if meter is not None:
            row["meter"] = deepcopy(meter)
        self._rows.append(row)
        return deepcopy(row)

    def rows(self, *, team=None):
        return [
            deepcopy(row) for row in self._rows
            if team is None or row["team"] == team
        ]

    def counts(self, *, team=None):
        return dict(Counter(row["reason"] for row in self.rows(team=team)))

    def settlements(self, team):
        periods = {}
        origins = {}
        for row in self._rows:
            meter = row.get("meter")
            if row["team"] != team or not meter or not meter["charged"]:
                continue
            period, charged = meter["period"], meter["charged"]
            current = periods.setdefault(period, {
                "period": period, "gross": 0, "refunded": 0, "credit_in": 0,
            })
            if charged > 0:
                origins[row["ticket"]] = period
                current["gross"] += charged
            elif "parts" in meter:
                for part in meter["parts"]:
                    source = origins[part["ticket"]]
                    periods[source]["refunded"] += part["amount"]
                    if source != period:
                        current["credit_in"] += part["amount"]
            else:
                source = origins[row["notes"]["of"]]
                periods[source]["refunded"] -= charged
                if source != period:
                    current["credit_in"] -= charged
        for entry in periods.values():
            entry["net"] = entry["gross"] - entry["refunded"]
        return [periods[p] for p in sorted(periods)]

    def lines(self):
        return "\n".join(
            json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            for row in self._rows
        )
