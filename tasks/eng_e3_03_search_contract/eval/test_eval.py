import pytest
from src.models import Hit, Document
from src.ranking import rank
from src.service import Search


@pytest.mark.retrieval
def test_near_ties():
    rows = [Hit("x", 3, 1.0000004, "b"), Hit("x", 1, 1.0000001, "a"), Hit("x", 1, 1.0000003, "c")]
    before = rows.copy()
    result = rank(rows)
    assert len(result) == 1 and result[0] is before[1]
    assert rows == before


@pytest.mark.core_logic
def test_rounded_global_cutoff():
    high = Hit("z", 0, 1.0000004, "higher raw score")
    first = Hit("a", 7, 1.0000001, "earlier id")
    assert rank([high, first]) == [first, high]
    assert rank([high, first], limit=1) == [first]


@pytest.mark.core_logic
def test_global_order():
    rows = [Hit(k, 0, -1, "") for k in ["x", "X", " x", "b"]]
    rows.extend([Hit("x", 2, 2, ""), Hit("x", 3, 3, "")])
    assert rank(iter(rows), 3) == [rows[-1], rows[2], rows[1]]
    assert rank(rows, 100) == [rows[-1], rows[2], rows[1], rows[3]]


@pytest.mark.plan_contract
def test_limit_first():
    for bad in [False, -1, 101, 2.0, None]:
        source = iter([None])
        with pytest.raises(ValueError, match="^limit$"):
            rank(source, bad)
        assert next(source) is None


@pytest.mark.plan_contract
def test_zero_validation():
    source = iter([Hit("a", 0, 0, ""), Hit("  ", -2, None, ""), 7])
    with pytest.raises(ValueError, match="^id:1$"):
        rank(source, 0)
    assert next(source) == 7
    assert rank([], 0) == []


@pytest.mark.retrieval
def test_field_errors():
    ok = Hit("a", 0, 1, "")
    with pytest.raises(TypeError, match="^hit:1$"):
        rank([ok, {}], 1)
    for part in [True, -1, 0.5]:
        with pytest.raises(ValueError, match="^part:0$"):
            rank([Hit("x", part, None, "")])
    for score in [False, "1", float("nan"), float("inf"), -float("inf")]:
        with pytest.raises(ValueError, match="^score:1$"):
            rank([ok, Hit("a", 0, score, "")], 1)


@pytest.mark.regression
def test_service_page():
    engine = Search.build([Document("z", "rain rain"), Document("a", "rain")], {"width": 1})
    assert [(h.doc_id,h.part,h.snippet) for h in engine.search("rain")] == [("a",0,"rain"), ("z",0,"rain")]

@pytest.mark.plan_contract
def test_score_type_identity():
    from enum import IntEnum

    class Status(IntEnum):
        OK = 200

    with pytest.raises(ValueError, match="^score:0$"):
        rank([Hit("x", 0, Status.OK, "")])


@pytest.mark.retrieval
def test_builtin_fields_and_large_scores():
    class Number(int):
        pass

    class Text(str):
        pass

    class DecimalScore(float):
        pass

    with pytest.raises(ValueError, match="^limit$"):
        rank([], Number(3))
    with pytest.raises(ValueError, match="^id:0$"):
        rank([Hit(Text("x"), 0, 1, "")])
    with pytest.raises(ValueError, match="^part:0$"):
        rank([Hit("x", Number(0), 1, "")])
    with pytest.raises(ValueError, match="^score:0$"):
        rank([Hit("x", 0, DecimalScore(1), "")])
    huge = Hit("z", 0, 10 ** 400, "")
    assert rank([Hit("a", 0, 1.0, ""), huge], 1)[0] is huge
