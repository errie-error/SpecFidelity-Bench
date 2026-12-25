from copy import deepcopy


class Archive:
    """Store detached training batches for final reporting."""

    def __init__(self):
        self._batches = []

    def commit(self, events):
        if events:
            self._batches.append(deepcopy(events))

    def batches(self):
        return deepcopy(self._batches)

    def count(self):
        return sum(map(len, self._batches))
