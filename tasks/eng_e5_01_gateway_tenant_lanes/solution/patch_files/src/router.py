"""Model resolution and upstream failover."""
from copy import deepcopy
from dataclasses import dataclass

from .billing import render


@dataclass(frozen=True)
class Route:
    model: str
    providers: tuple[str, ...]


def resolve(settings, model, tenant):
    canonical = settings.aliases.get(model, model)
    if canonical not in settings.routes:
        return None
    chain = settings.routes[canonical]
    rule = settings.lanes.get(tenant, {}).get(canonical)
    if rule:
        first = rule["first"]
        chain = (first,) + tuple(p for p in chain if p != first)
    return Route(canonical, chain)


@dataclass
class Outcome:
    status: int
    provider: str
    body: object
    attempts: list

    @property
    def ok(self):
        return 200 <= self.status < 300


def dispatch(route, prompt, send):
    """send(provider, prompt) -> (HTTP status, response payload)."""
    attempts = []
    for provider in route.providers:
        status, body = send(provider, prompt)
        attempts.append((provider, status))
        if status < 500:
            break
    return Outcome(status, provider, body, attempts)


@dataclass
class Batch:
    queue: list
    prices: list
    receipt: dict | None = None


def reserve_batch(gateway, tenant, batch_id, items, now):
    limiter = gateway.limiter
    key = (tenant, batch_id)
    if key in limiter.batches:
        return {"status": 409, "error": "duplicate_batch"}
    bad = {"status": 400, "error": "bad_request"}
    if not isinstance(items, list) or not items:
        return bad

    queue, prices = [], []
    for item in items:
        if not isinstance(item, dict):
            return bad
        model, prompt = item.get("model"), item.get("prompt")
        if not all(isinstance(x, str) and x for x in (model, prompt)):
            return bad
        route = resolve(gateway.settings, model, tenant)
        if route is None:
            return {"status": 404, "error": "unknown_model"}
        units = item.get("units", 1)
        if type(units) is not int or units < 1:
            return {"status": 400, "error": "bad_units"}
        queue.append((route, prompt))
        prices.append(limiter.price(tenant, route.model, units))

    wait = limiter.hold(prices, now)
    if wait != 0:
        return {"status": 429, "error": "rate_limit", "retry_after": wait}
    limiter.batches[key] = Batch(queue, prices)
    return {"status": 202}


def finish_batch(gateway, tenant, batch_id, send, now):
    limiter = gateway.limiter
    batch = limiter.batches.get((tenant, batch_id))
    if batch is None:
        return {"status": 404, "error": "unknown_batch"}
    if batch.receipt is not None:
        return deepcopy(batch.receipt)

    outcomes, results = [], []
    if send is not None:
        for route, prompt in batch.queue:
            outcome = dispatch(route, prompt, send)
            outcomes.append(outcome)
            reply = {"status": outcome.status, "provider": outcome.provider}
            if not outcome.ok:
                results.append({**reply, "error": "upstream"})
                break
            results.append({**reply, "model": route.model, **render(outcome.body)})

    decisions = limiter.settle(batch.prices, len(outcomes), now)
    for (route, _), decision, outcome in zip(batch.queue, decisions, outcomes):
        gateway.journal.append(now, tenant, route, decision, outcome, batch_id=batch_id)
    state = "cancelled" if send is None else "settled"
    batch.receipt = {"status": 200, "state": state, "results": results}
    batch.queue.clear()
    batch.prices.clear()
    return deepcopy(batch.receipt)
