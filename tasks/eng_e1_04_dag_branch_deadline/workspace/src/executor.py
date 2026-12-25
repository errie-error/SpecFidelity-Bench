"""Dispatch a synchronous job to a local operator."""
from copy import deepcopy


def constant(payload, inputs):
    return payload


def total(payload, inputs):
    return sum(inputs.values(), 0 if payload is None else payload)


def collect(payload, inputs):
    return list(inputs.values())


def reject(payload, inputs):
    raise RuntimeError(str(payload))


BUILTINS = {"const": constant, "sum": total, "collect": collect, "fail": reject}


class Executor:
    def __init__(self, plugins=None):
        self.registry = BUILTINS.copy()
        if plugins:
            self.registry.update(plugins)

    def run(self, job, inputs):
        op = job.get("op", "const")
        if op not in self.registry:
            raise LookupError(op)
        handler = self.registry[op]
        return handler(deepcopy(job.get("value")), deepcopy(inputs))
