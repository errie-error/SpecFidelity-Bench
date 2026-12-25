"""Single-worker request handler. Upstream I/O is injected by the host."""
from .audit import Journal
from .billing import render
from .config import load
from .limits import Limiter
from .router import dispatch, resolve


def error(status, code, **details):
    return {"status": status, "error": code, **details}


class Gateway:
    def __init__(self, raw=None):
        self.settings = load(raw)
        self.limiter = Limiter(self.settings)
        self.journal = Journal()

    def handle(self, request, send, now):
        tenant = request.get("tenant")
        model = request.get("model")
        prompt = request.get("prompt")
        if not all(isinstance(x, str) and x for x in (tenant, model, prompt)):
            return error(400, "bad_request")
        route = resolve(self.settings, model, tenant)
        if route is None:
            return error(404, "unknown_model")
        units = request.get("units", 1)
        if type(units) is not int or units < 1:
            return error(400, "bad_units")

        decision = self.limiter.take(tenant, route.model, units, now)
        if not decision.allowed:
            self.journal.append(now, tenant, route, decision, None)
            return error(429, "rate_limit", retry_after=decision.retry_after)

        result = dispatch(route, prompt, send)
        self.journal.append(now, tenant, route, decision, result)
        if not result.ok:
            return error(result.status, "upstream", provider=result.provider)
        return {
            "status": result.status,
            "model": route.model,
            "provider": result.provider,
            **render(result.body),
        }
