from copy import deepcopy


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
        self._receipts = {}

    def submit(self, job):
        settings = self.budget.settings
        key = (job.team, job.ticket)
        if settings.span is not None and key in self._receipts:
            return deepcopy(self._receipts[key])
        if job.tool == settings.reversal_tool:
            final, refund = self.budget.reverse(job)
            charged = -refund
        else:
            choice = self.policy.decide(job)
            final = self.budget.admit(job, choice)
            if settings.span is None:
                return self.journal.record(job, final)
            charged = job.units * settings.rates.get(job.tool, 1) if final.allowed else 0
        meter = {
            "period": job.tick // settings.span,
            "charged": charged,
            "left": self.budget.remaining(job.team),
        }
        if charged < 0 and self.budget._parts:
            meter["parts"] = self.budget._parts
        row = self.journal.record(job, final, meter=meter)
        self._receipts[key] = deepcopy(row)
        return row

    def run(self, jobs):
        return [self.submit(job) for job in jobs]

    def report(self, team):
        reasons = self.journal.counts(team=team)
        result = {
            "requests": sum(reasons.values()),
            "reasons": reasons,
            "remaining": self.budget.remaining(team),
        }
        if self.budget.settings.reversal_tool is not None:
            result["settlements"] = self.journal.settlements(team)
        return result
