"""Model resolution and upstream failover."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Route:
    model: str
    providers: tuple[str, ...]


def resolve(settings, model, tenant):
    canonical = settings.aliases.get(model, model)
    if canonical not in settings.routes:
        return None
    return Route(canonical, settings.routes[canonical])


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
        for turn in range(2):
            status, body = send(provider, prompt)
            attempts.append((provider, status))
            if len(attempts) == 4 or status not in (429, 502, 503, 504):
                return Outcome(status, provider, body, attempts)
            if status not in (429, 504) or turn:
                break
    return Outcome(status, provider, body, attempts)
