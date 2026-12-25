from .catalog import Catalog
from .index import Index
from .recorder import Recorder
from .report import export
from .retention import Checkpoints
from .snapshot import save


class Tracker:
    """Coordinate metric streams and local artifacts for a single project."""

    def __init__(self, defaults=None):
        self.catalog = Catalog(defaults)
        self.index = Index()
        self.files = Checkpoints()
        self._streams = {}
        self._locations = {}

    def start(self, run, *, options=None, labels=None, env=None):
        stream = Recorder(options)
        self.catalog.submit(run, labels, env)
        self._streams[run] = stream
        return stream

    def checkpoint(self, run, step, key, path, score=None):
        if self._streams[run].closed:
            raise RuntimeError("closed")
        self.files.add(key, run, step, score)
        self.index.put(run, step, path, artifact=key)
        self._locations[key] = (run, step)

    def prune(self, limit):
        removed = self.files.prune(limit)
        for key in removed:
            run, step = self._locations.pop(key)
            row = self.index.lookup(run, step)
            if row and row["artifact"] == key:
                self.index.remove(run, step)
        return removed

    def report(self, run):
        return {
            "metadata": self.catalog.get(run),
            "metrics": export(self._streams[run]),
            "checkpoints": self.index.active(run),
        }

    def finish(self, run, path):
        stream = self._streams[run]
        stream.close()
        metrics = {name: value for name, _, value in self._last_values(stream)}
        return save(path, {"run": run, "metrics": metrics})

    @staticmethod
    def _last_values(stream):
        names = {p["name"] for batch in stream.archive.batches() for p in batch}
        for name in sorted(names):
            step, value = stream.series(name)[-1]
            yield name, step, value
