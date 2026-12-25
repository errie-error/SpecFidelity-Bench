from .defaults import fallback
from .match import select
from .table import dump, load


class Policy:
    def __init__(self, rows=()):
        self._rules = load(rows)

    def decide(self, job):
        return select(self._rules, job) or fallback(job)

    def export(self):
        return dump(self._rules)

    def reload(self, rows):
        """Return changed keys for the operator's change log."""
        incoming = load(rows)
        before = {rule.key: rule for rule in self._rules}
        after = {rule.key: rule for rule in incoming}
        changes = {
            "added": [key for key in after if key not in before],
            "removed": [key for key in before if key not in after],
            "updated": [
                key for key in after
                if key in before and before[key] != after[key]
            ],
        }
        self._rules = incoming
        return changes

    def compare(self, rows, jobs):
        """Preview only changes to decisions, without installing a table."""
        other = Policy(rows)
        changes = []
        for job in jobs:
            old = self.decide(job)
            new = other.decide(job)
            if old != new:
                changes.append((job.ticket, old, new))
        return changes
