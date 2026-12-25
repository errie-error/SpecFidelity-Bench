"""Dispatch a synchronous job to a local operator."""
from copy import deepcopy
from inspect import signature


def constant(payload, inputs):
    return payload


def total(payload, inputs):
    return sum(inputs.values(), 0 if payload is None else payload)


def collect(payload, inputs):
    return list(inputs.values())


def reject(payload, inputs):
    raise RuntimeError(str(payload))


BUILTINS = {"const": constant, "sum": total, "collect": collect, "fail": reject}


def _legacy(handler, payload, parents):
    try:
        call = signature(handler)
    except (TypeError, ValueError):
        return handler(payload, parents)
    try:
        call.bind(payload, parents)
    except TypeError:
        return handler(payload, inputs=parents)
    return handler(payload, parents)


class Executor:
    def __init__(self, plugins=None):
        self.registry = BUILTINS.copy()
        if plugins:
            self.registry.update(plugins)

    def _resolve(self, op, versions):
        paths = [(op, versions, set(), 0)]
        first_error = first_site = best = None
        while paths:
            name, versions, seen, cost = paths.pop()
            while True:
                if name in seen or name not in self.registry:
                    if first_error is None:
                        first_error = ValueError("alias cycle") if name in seen else LookupError(name)
                    break
                seen.add(name)
                handler = self.registry[name]
                if isinstance(handler, str):
                    name = handler
                    continue
                if isinstance(handler, dict):
                    versions.intersection_update(handler["versions"])
                    target = handler["target"]
                    if isinstance(target, str):
                        name = target
                        continue
                    # Stack order preserves the manifest's first quote on ties.
                    for edge in reversed(target):
                        paths.append((edge["name"], versions.copy(), seen.copy(), cost + edge["cost"]))
                    break

                if first_site is None:
                    first_site = name
                versions.intersection_update(getattr(handler, "dag_versions", (1, 2)))
                execute = getattr(handler, "execute", None) if 2 in versions else None
                if callable(execute) or (1 in versions and callable(handler)):
                    score = (2 if callable(execute) else 1, -cost)
                    if best is None or score > best[0]:
                        best = score, name, handler, execute
                break
        if best is not None:
            return best[1:]
        if first_site is not None:
            raise ValueError("no compatible protocol: " + first_site)
        raise first_error

    def run(self, job, inputs):
        op = job.get("op", "const")
        versions = {1, 2}.intersection(job.get("versions", (1, 2)))
        name, handler, execute = self._resolve(op, versions)

        payload = deepcopy(job.get("value"))
        parents = deepcopy(inputs)
        if handler is collect and "needs" in job:
            parents = {key: parents[key] for key in dict.fromkeys(job["needs"])}
        if callable(execute):
            return execute({"node": job["id"], "op": op, "resolved": name,
                            "value": payload, "inputs": parents})
        return _legacy(handler, payload, parents)
