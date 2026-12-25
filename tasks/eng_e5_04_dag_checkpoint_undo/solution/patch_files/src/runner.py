"""Serial driver. Step boundaries are safe points for checkpointing."""
import json
from collections import deque

from .config import natural, settings, undo_policy
from .executor import Executor
from .graph import Graph
from .policy import decide
from .store import Journal, validate_undo


class Runner:
    def __init__(self, jobs, options=None, plugins=None, cache=None, snapshot=None):
        self.graph = Graph(jobs)
        self.options = settings(options)
        self.executor = Executor(plugins)
        self.cache = {} if cache is None else cache
        self.log = Journal(snapshot)
        if tuple(self.log.index) != self.graph.order[:len(self.log.rows)]:
            raise ValueError("invalid prefix")
        self._queue = None
        if self.options["rollback"]:
            self._fair = options.get("undo_order") == "fair"
            self._policies = {
                name: undo_policy(job["undo"])
                for name, job in self.graph.jobs.items() if "undo" in job
            }
            if self.log.rows and self.log.rows[-1]["state"] == "failed":
                self._start_undo()
            elif self.log.undo:
                raise ValueError("undo history")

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

    def _start_undo(self):
        self._queue = deque(
            row["node"] for row in reversed(self.log.rows)
            if row["state"] == "ok" and "undo" in self.graph.jobs[row["node"]]
        )
        self._pending = {}
        if self._fair:
            self._below = {name: set(self.graph.descendants(name)) for name in self._queue}
        self._select()
        for entry in self.log.undo:
            if not self._queue:
                raise ValueError("undo history")
            name = self._head
            validate_undo(entry, name, self._attempt, self._policies[name][1])
            self._advance(entry)

    def _select(self):
        if not self._queue:
            return
        if self._fair:
            remaining = set(self._queue)
            ready = (name for name in self._queue if self._below[name].isdisjoint(remaining))
            # min is stable: the queue retains reverse settlement order.
            self._head = min(ready, key=lambda name: self._pending.get(name, {}).get("attempt", 0))
        else:
            self._head = self._queue[0]
        self._attempt = self._pending.get(self._head, {}).get("attempt", 0) + 1

    def _advance(self, entry):
        if entry.get("retry"):
            self._pending[self._head] = entry
        else:
            self._pending.pop(self._head, None)
            self._queue.remove(self._head)
        self._select()

    def _compensate(self):
        if not self._queue:
            return False
        name = self._head
        op, retries = self._policies[name]
        value = self.log.index[name]["value"]
        entry = {"node": name, "error": None}
        if retries is not None:
            failed = self.log.rows[-1]["node"]
            value = {
                "key": [failed, name],
                "attempt": self._attempt,
                "result": value,
                "last_error": self._pending.get(name, {}).get("error"),
            }
            entry.update(attempt=self._attempt, retry=False)
        try:
            self.executor.run({"id": name, "op": op, "value": value},
                              self.log.inputs(self.graph.parents[name]))
        except Exception as exc:
            entry["error"] = str(exc)
            if retries is not None and isinstance(exc, TimeoutError):
                entry["retry"] = self._attempt <= retries
        self.log.undo.append(entry)
        self._advance(entry)
        return True

    def step(self):
        if self._queue is not None:
            return self._compensate()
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
        if self.options["rollback"] and result[0] in ("ok", "cached"):
            # Match the checkpoint representation without sorting the parent ID map.
            state, value, attempts = result
            value = json.loads(json.dumps(value, sort_keys=True, ensure_ascii=False))
            result = state, value, attempts
        self.log.append(name, *result)
        if self.options["rollback"] and result[0] == "failed":
            self._start_undo()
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
