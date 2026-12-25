import pytest

from src.snapshot import load
from src.tracker import Tracker


@pytest.mark.regression
def test_run(tmp_path):
    project = Tracker()
    stream = project.start("one", labels={"team": "A"})
    assert project.catalog.select(team="A") == ["one"]
    stream.log("loss", 3, 1.25)
    project.checkpoint("one", 3, "k", "step3.bin")
    assert project.prune(1) == []
    assert project.index.latest("one")["artifact"] == "k"
    path = tmp_path / "manifest.json"
    assert project.finish("one", path) is True
    assert load(path) == {"run": "one", "metrics": {"loss": 1.25}}
    assert project.report("one")["metrics"]["closed"] is True
    with pytest.raises(RuntimeError):
        stream.log("loss", 4, 1)
