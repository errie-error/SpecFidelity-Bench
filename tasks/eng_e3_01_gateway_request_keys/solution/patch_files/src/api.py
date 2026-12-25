"""Single-worker request handler. Upstream I/O is injected by the host."""
import re
from copy import deepcopy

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
        self.cache = {}

    def handle(self, request, send, now):
        tenant = request.get("tenant")
        model = request.get("model")
        prompt = request.get("prompt")
        if not all(isinstance(x, str) and x for x in (tenant, model, prompt)):
            return error(400, "bad_request")
        key = request.get("key")
        if "key" in request and (
            not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", key)
        ):
            return error(400, "bad_key")
        route = resolve(self.settings, model, tenant)
        if route is None:
            return error(404, "unknown_model")
        units = request.get("units", 1)
        if type(units) is not int or units < 1:
            return error(400, "bad_units")

        if key is None:
            return self._execute(tenant, route, units, prompt, send, now)
        scope = (tenant, key)
        signature = (route.model, prompt, units)
        entry = self.cache.get(scope)
        if entry and now < entry[0]:
            if signature != entry[1]:
                return error(409, "key_conflict")
            return deepcopy(entry[2])
        response = self._execute(tenant, route, units, prompt, send, now)
        if 200 <= response["status"] < 300:
            self.cache[scope] = (now + 60, signature, deepcopy(response))
        return response

    def _execute(self, tenant, route, units, prompt, send, now):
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
