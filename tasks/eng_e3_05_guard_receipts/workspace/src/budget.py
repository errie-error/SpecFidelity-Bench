from .model import Choice


class Budget:
    """Lifetime allowance per team; rejected requests never consume units."""

    def __init__(self, settings):
        self.settings = settings
        self._used = {}

    def remaining(self, team):
        return self.settings.cap(team) - self._used.get(team, 0)

    def admit(self, job, choice):
        if not choice.allowed:
            return choice
        if job.units > self.remaining(job.team):
            return Choice(False, "limit", choice.key)
        self._used[job.team] = self._used.get(job.team, 0) + job.units
        return choice

    def usage(self):
        return dict(self._used)

    def reset(self, team):
        return self._used.pop(team, 0)
