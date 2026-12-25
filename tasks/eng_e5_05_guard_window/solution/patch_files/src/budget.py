from dataclasses import dataclass

from .model import Choice


@dataclass
class _Charge:
    period: int
    rate: int
    key: str | None
    units_left: int


def _allocate(charges, period, units, ceiling):
    # For equal prefix units and amount the feasible suffixes coincide.
    # Keep only the best (credit, allocation) at each such state.
    states = {(0, 0): (0, ())}
    for charge in charges:
        next_states = {}
        for (count, amount), (credit, vector) in states.items():
            bound = min(charge.units_left, units - count, (ceiling - amount) // charge.rate)
            for take in range(bound + 1):
                refund = take * charge.rate
                key = count + take, amount + refund
                extra = refund if charge.period < period else 0
                score = credit + extra, vector + (take,)
                if key not in next_states or score > next_states[key]:
                    next_states[key] = score
        states = next_states
    return max(((amount, vector) for (count, amount), (_, vector) in states.items()
                if count == units), default=None)


class Budget:
    """Lifetime or fixed-window allowance per team; rejected requests never consume units."""

    def __init__(self, settings):
        self.settings = settings
        self._used = {}
        self._period = {}
        self._credit = {}
        self._charges = {}
        self._parts = []

    def remaining(self, team):
        return self.settings.cap(team) + self._credit.get(team, 0) - self._used.get(team, 0)

    def _advance(self, team, period):
        if period > self._period.get(team, -1):
            self._period[team] = period
            self._used.pop(team, None)
            self._credit.pop(team, None)
            if team in self._charges:
                self._charges[team] = {
                    ticket: charge for ticket, charge in self._charges[team].items()
                    if charge.period == period - 1
                }

    def admit(self, job, choice):
        units = job.units
        if self.settings.span is not None:
            period = job.tick // self.settings.span
            last = self._period.get(job.team, -1)
            if period < last:
                return Choice(False, "late", choice.key)
            self._advance(job.team, period)
            rate = self.settings.rates.get(job.tool, 1)
            units *= rate
        if not choice.allowed or units == 0:
            return choice
        if units > self.remaining(job.team):
            return Choice(False, "limit", choice.key)
        self._used[job.team] = self._used.get(job.team, 0) + units
        if self.settings.reversal_tool is not None:
            self._charges.setdefault(job.team, {})[job.ticket] = _Charge(
                period, rate, choice.key, job.units)
        return choice

    def reverse(self, job):
        self._parts = []
        team = job.team
        period = job.tick // self.settings.span
        if period < self._period.get(team, -1):
            return Choice(False, "late"), 0
        self._advance(team, period)
        ticket = job.notes.get("of")
        if self.settings.pool_reversals and isinstance(ticket, dict):
            return self._reverse_pool(team, period, ticket, job.units)
        charge = self._charges.get(team, {}).get(ticket) if isinstance(ticket, str) else None
        if charge is None or not charge.units_left:
            return Choice(False, "unavailable"), 0
        if job.units > charge.units_left:
            return Choice(False, "excess", charge.key), 0

        refund = self._apply(team, period, charge, job.units)
        return Choice(True, "reversed", charge.key), refund

    def _reverse_pool(self, team, period, reference, units):
        pool = reference.get("pool")
        ceiling = reference.get("ceiling")
        if (set(reference) != {"pool", "ceiling"} or not isinstance(pool, list)
                or not all(isinstance(ticket, str) for ticket in pool)
                or type(ceiling) is not int or ceiling < 0):
            return Choice(False, "unavailable"), 0
        charges = self._charges.get(team, {})
        candidates = {ticket: charges[ticket] for ticket in pool
                      if ticket in charges and charges[ticket].units_left}
        if not candidates:
            return Choice(False, "unavailable"), 0
        plan = _allocate(candidates.values(), period, units, ceiling)
        if plan is None:
            return Choice(False, "excess"), 0
        total, allocation = plan
        for (ticket, charge), take in zip(candidates.items(), allocation):
            if take:
                refund = self._apply(team, period, charge, take)
                self._parts.append({"ticket": ticket, "units": take, "amount": refund})
        return Choice(True, "reversed"), total

    def _apply(self, team, period, charge, units):
        refund = units * charge.rate
        charge.units_left -= units
        if charge.period == period:
            self._used[team] -= refund
            if not self._used[team]:
                del self._used[team]
        else:
            self._credit[team] = self._credit.get(team, 0) + refund
        return refund

    def usage(self):
        return dict(self._used)

    def reset(self, team):
        self._period.pop(team, None)
        self._charges.pop(team, None)
        self._credit.pop(team, None)
        return self._used.pop(team, 0)
