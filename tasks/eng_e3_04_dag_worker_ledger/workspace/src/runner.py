"""Serial driver. Step boundaries are safe points for checkpointing."""
from .config import natural, settings
from .executor import Executor
from .graph import Graph
from .policy import decide
from .store import Journal


class Runner:
    def __init__(self, jobs, options=None, plugins=None, cache=None, snapshot=None):
        self.graph = Graph(jobs)
        self.options = settings(options)
        self.executor = Executor(plugins)
        self.cache = {} if cache is None else cache
        self.log = Journal(snapshot)
        if tuple(self.log.index) != self.graph.order[:len(self.log.rows)]:
            raise ValueError("invalid prefix")

    def _execute(self, job, deps):
        limit = natural(job.get("retries", self.options["retries"]), "retries")
        inputs = self.log.inputs(deps)
        for attempt in range(1, limit + 2):
            try:
                value = self.executor.run(job, inputs)
            except Exception as exc:
                if attempt > limit:
                    return "failed", str(exc), attempt
            else:
                return "ok", value, attempt

    def step(self):
        cursor = len(self.log.rows)
        if cursor == len(self.graph.order):
            return False
        name = self.graph.order[cursor]
        job = self.graph.jobs[name]
        deps = self.graph.parents[name]
        states = {dep: self.log.index[dep]["state"] for dep in deps}
        action = decide(job, states, 0)
        if action == "skip":
            result = "skipped", None, 0
        elif self.options["cache"] and name in self.cache:
            result = "cached", self.cache[name], 0
        else:
            result = self._execute(job, deps)
        self.log.append(name, *result)
        return True

    def run(self):
        while self.step():
            pass
        return self.log.states()

    def report(self):
        """Summarize even a partially completed run."""
        rows = self.log.rows
        return {
            "remaining": len(self.graph.order) - len(rows),
            "attempts": sum(row["attempts"] for row in rows),
            "errors": {
                row["node"]: row["value"] for row in rows if row["state"] == "failed"
            },
        }
