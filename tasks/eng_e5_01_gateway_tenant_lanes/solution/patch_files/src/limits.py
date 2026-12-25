"""Token buckets. Timestamps are integer seconds supplied by the caller."""
from collections import Counter
from dataclasses import dataclass


@dataclass
class Bucket:
    tokens: int
    updated: int
    held: int = 0


@dataclass(frozen=True)
class Decision:
    allowed: bool
    left: int
    retry_after: int | None
    charged: int = 0


class Limiter:
    def __init__(self, settings):
        self.settings = settings
        self.buckets = {}
        self.batches = {}

    def price(self, tenant, model, units):
        rule = self.settings.lanes.get(tenant, {}).get(model)
        key = (tenant, model) if rule else tenant
        if rule:
            units *= rule["weight"]
        return key, units

    def _bucket(self, key, now):
        capacity = self.settings.capacity
        bucket = self.buckets.setdefault(key, Bucket(capacity, now))
        if now > bucket.updated:
            earned = self.settings.refill * (now - bucket.updated)
            bucket.tokens = min(capacity - bucket.held, bucket.tokens + earned)
            bucket.updated = now
        return bucket

    def _wait(self, bucket, units):
        if units <= bucket.tokens:
            return 0
        rate = self.settings.refill
        if not rate or units > self.settings.capacity - bucket.held:
            return None
        return (units - bucket.tokens + rate - 1) // rate

    def take(self, tenant, model, units, now):
        key, units = self.price(tenant, model, units)
        bucket = self._bucket(key, now)
        wait = self._wait(bucket, units)
        if wait != 0:
            return Decision(False, bucket.tokens, wait)
        bucket.tokens -= units
        return Decision(True, bucket.tokens, 0, units)

    def hold(self, prices, now):
        totals = Counter()
        for key, cost in prices:
            totals[key] += cost
        waits = [self._wait(self._bucket(key, now), cost) for key, cost in totals.items()]
        if None in waits:
            return None
        if max(waits):
            return max(waits)
        for key, cost in totals.items():
            bucket = self.buckets[key]
            bucket.tokens -= cost
            bucket.held += cost
        return 0

    def settle(self, prices, sent, now):
        # Refill under the old ceiling, then release only the unsent suffix.
        for index, (key, cost) in enumerate(prices):
            bucket = self._bucket(key, now)
            bucket.held -= cost
            if index >= sent:
                bucket.tokens += cost
        return [Decision(True, self.buckets[key].tokens, 0, cost)
                for key, cost in prices[:sent]]
