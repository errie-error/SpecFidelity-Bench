"""Compile a job manifest into a stable execution order."""
from copy import deepcopy
from heapq import heapify, heappush, heappop


class Graph:
    def __init__(self, jobs):
        self.jobs = {}
        self.parents = {}
        self.children = {}
        for raw in jobs:
            job = deepcopy(raw)
            name = job["id"]
            if not isinstance(name, str) or not name or name in self.jobs:
                raise ValueError("bad job id")
            self.jobs[name] = job
            self.children[name] = []
            self.parents[name] = tuple(dict.fromkeys(job.get("needs", ())))

        for name, deps in self.parents.items():
            for dep in deps:
                if dep not in self.jobs:
                    raise ValueError(f"unknown dependency: {dep}")
                self.children[dep].append(name)
        self.order = tuple(self._sort())

    def _sort(self):
        rank = {name: i for i, name in enumerate(self.jobs)}
        degree = {name: len(deps) for name, deps in self.parents.items()}
        ready = [(rank[n], n) for n in degree if not degree[n]]
        heapify(ready)
        while ready:
            _, name = heappop(ready)
            yield name
            for child in self.children[name]:
                degree[child] -= 1
                if degree[child] == 0:
                    heappush(ready, (rank[child], child))
        if any(degree.values()):
            raise ValueError("cycle")

    def descendants(self, name):
        seen = {name}
        for node in self.order:
            if node in seen:
                seen.update(self.children[node])
        return [node for node in self.order if node in seen and node != name]
