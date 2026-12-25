"""Token buckets. Timestamps are integer seconds supplied by the caller."""
from dataclasses import dataclass


@dataclass
class Bucket:
    tokens: int
    updated: int


@dataclass(frozen=True)
class Decision:
    allowed: bool
    left: int
    retry_after: int | None


class Limiter:
    def __init__(self, settings):
        self.settings = settings
        self.buckets = {}

    def take(self, tenant, model, units, now):
        capacity = self.settings.capacity
        rate = self.settings.refill
        key = tenant
        bucket = self.buckets.setdefault(key, Bucket(capacity, now))
        if now > bucket.updated:
            earned = rate * (now - bucket.updated)
            bucket.tokens = min(capacity, bucket.tokens + earned)
            bucket.updated = now
        if units > bucket.tokens:
            wait = None
            if rate and units <= capacity:
                wait = (units - bucket.tokens + rate - 1) // rate
            return Decision(False, bucket.tokens, wait)
        bucket.tokens -= units
        return Decision(True, bucket.tokens, 0)
