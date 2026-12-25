from .budget import Budget
from .journal import Journal
from .policy import Policy
from .settings import configure


class Studio:
    """Simulate a queue of album operations without executing any tool."""

    def __init__(self, rows=(), config=None):
        self.policy = Policy(rows)
        self.budget = Budget(configure(config or {}))
        self.journal = Journal()

    def submit(self, job):
        choice = self.policy.decide(job)
        final = self.budget.admit(job, choice)
        return self.journal.record(job, final)

    def run(self, jobs):
        return [self.submit(job) for job in jobs]

    def report(self, team):
        reasons = self.journal.counts(team=team)
        return {
            "requests": sum(reasons.values()),
            "reasons": reasons,
            "remaining": self.budget.remaining(team),
        }
