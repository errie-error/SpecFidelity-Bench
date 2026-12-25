import pytest
from src.models import Document
from src.service import Search


@pytest.mark.regression
def test_query_round_trip():
    engine = Search.build([Document("doc", "Wind rain"), Document("p", "wind", "staff")])
    loaded = Search.open(engine.snapshot())
    hit, = loaded.search("WIND", "public")
    assert (hit.doc_id, hit.part, hit.snippet) == ("doc", 0, "wind rain")
    assert hit.score > 0
    assert loaded.batch(["", "fog"]) == [[], []]


@pytest.mark.regression
def test_import_and_remove():
    engine = Search.build([])
    assert engine.import_lines(['{"doc_id":"d","text":"river"}'])["tokens"] == 1
    assert engine.index.vocabulary("RI") == [("river", 1)]
    assert engine.delete_group("public") == 1
    assert engine.search("river") == []
