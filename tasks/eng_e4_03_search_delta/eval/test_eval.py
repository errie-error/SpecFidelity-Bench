import pytest
import json
from unittest.mock import patch
from src.index import Index, parse
from src.models import Document as D
from src.service import Search
from src.store import dump


@pytest.mark.retrieval
def test_parse_budget():
    i = Index([D("a","red"), D("b","old")])
    old = i.passages["a",0]
    with patch("src.index.parse", wraps=parse) as spy:
        assert i.apply(iter([D("c","tmp"), D("a","red","new"), D("b","blue"), D("c","")])) is None
        assert [call.args[0].text if call.args else call.kwargs["document"].text for call in spy.call_args_list] == ["blue",""]
    assert i.passages["a",0] is old
    assert next(i.candidates("red","new")).doc_id == "a"


@pytest.mark.plan_contract
def test_posting_views():
    i = Index([D("a","red red sea old"), D("b","sea")])
    old = i.postings
    i.apply([D("a","red sea new")])
    assert old["red"] == {("a",0):2} and "new" not in old
    assert i.postings["red"] == {("a",0):1} and "old" not in i.postings
    assert i.postings["sea"] is old["sea"]


@pytest.mark.core_logic
def test_reinsert():
    i = Index([D("a","x"), D("b","x")])
    row, posting = i.passages["a",0], i.postings["x"]
    i.apply(["a", D("a","x")])
    assert i.passages["a",0] is row
    assert i.postings["x"] is not posting and list(posting) == [("a",0), ("b",0)]
    assert [h.doc_id for h in i.candidates("x")] == ["b","a"]


@pytest.mark.plan_contract
def test_net_noop():
    i = Index([D("a","x")])
    d, p, t = i.documents, i.passages, i.postings
    i.apply(["absent", D("a","y"), D("a","x")])
    assert i.documents is d and i.passages is p and i.postings is t


@pytest.mark.plan_contract
def test_signed_zero_noop():
    i = Index([D("a", "sky", quality=0.0)])
    d, p, t = i.documents, i.passages, i.postings
    replacement = D("a", "sky", quality=-0.0)
    assert i.apply([replacement]) is None
    assert i.documents is d and i.passages is p and i.postings is t
    assert json.loads(dump(i)) == json.loads(dump(Index([replacement])))


@pytest.mark.regression
def test_rollback():
    i = Index([D("a","x")])
    before = dump(i)
    with pytest.raises(TypeError, match="^change$"):
        i.apply(["a", 42])
    with patch("src.index.parse", side_effect=RuntimeError("broken")):
        with pytest.raises(RuntimeError, match="broken"):
            i.apply(["a", D("b","y")])
    assert dump(i) == before and list(i.candidates("x")) == list(Index([D("a","x")]).candidates("x"))


@pytest.mark.regression
def test_old_snapshot():
    engine = Search.open('{"version":1,"documents":[{"doc_id":"a","text":"old"}]}')
    engine.import_lines(['{"doc_id":"a","text":"sky sky"}', '{"doc_id":"z","text":"sky"}'])
    fresh = Search.build([D("a","sky sky"), D("z","sky")])
    assert json.loads(engine.snapshot()) == json.loads(fresh.snapshot())
    assert engine.search("sky") == fresh.search("sky")
    assert engine.index.stats() == fresh.index.stats()
    assert engine.index.vocabulary() == [("sky",2)]


@pytest.mark.core_logic
def test_shrink():
    engine = Search.build([D("x","a b c d e"),D("y","b a")], {"width":2})
    i = engine.index
    i.apply([D("x","b")])
    assert list(i.passages) == [("x",0),("y",0)]
    assert i.average_length == 1.5
    assert list(i.postings["b"]) == [("x",0),("y",0)]
    assert i.vocabulary() == [("b",2),("a",1)]

@pytest.mark.plan_contract
def test_iterator_failure_is_atomic():
    i = Index([D("a", "red blue"), D("b", "red")])
    source_error = RuntimeError("log interrupted")
    docs, rows, postings = i.documents, i.passages, i.postings
    before_docs, before_rows = list(docs.items()), list(rows.items())
    before_terms = {term: (posting, list(posting.items())) for term, posting in postings.items()}
    before_stats, before_hits = i.stats(), list(i.candidates("red"))

    def stream():
        yield "a"
        yield D("b", "green green green")
        yield D("c", "yellow")
        raise source_error

    with pytest.raises(RuntimeError) as caught:
        i.apply(stream())
    assert caught.value is source_error
    assert i.documents is docs and i.passages is rows and i.postings is postings
    assert list(docs.items()) == before_docs and list(rows.items()) == before_rows
    assert list(postings) == list(before_terms)
    for term, (old, entries) in before_terms.items():
        assert postings[term] is old and list(old.items()) == entries
    assert i.stats() == before_stats and list(i.candidates("red")) == before_hits


def _parsed(spy):
    return [c.args[0] if c.args else c.kwargs["document"] for c in spy.call_args_list]


def _compare_build(engine, docs, width):
    fresh = Search.build(docs, {"width": width})
    i, ref = engine.index, fresh.index
    assert json.loads(engine.snapshot()) == json.loads(fresh.snapshot())
    assert list(i.passages.items()) == list(ref.passages.items())
    assert {t: list(p.items()) for t, p in i.postings.items()} == {
        t: list(p.items()) for t, p in ref.postings.items()
    }
    assert i.stats() == ref.stats() and i.average_length == ref.average_length
    assert i.vocabulary(limit=100) == ref.vocabulary(limit=100)
    for group in (None, "staff", "public"):
        assert list(i.candidates("blue red sea", group)) == list(ref.candidates("blue red sea", group))
        assert engine.batch(["sea", "red blue"], group) == fresh.batch(["sea", "red blue"], group)


@pytest.mark.core_logic
def test_swap_rekeys_both_indexes():
    engine = Search.build([D("a", "sea red red red"), D("b", "sea blue")], {"width": 2})
    i = engine.index
    rows, terms = i.passages, i.postings
    final = [D("a", "sea blue", "staff", 0.9), D("b", "sea red red red", quality=0.1)]
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply(reversed(final))
        assert not spy.called
    _compare_build(engine, final, 2)
    assert i.passages["a", 0].terms is rows["b", 0].terms
    assert i.passages["b", 1].terms is rows["a", 1].terms
    assert i.postings["sea"] is terms["sea"]
    assert i.postings["red"] is not terms["red"]
    assert list(terms["red"].items()) == [(("a", 0), 1), (("a", 1), 2)]


@pytest.mark.retrieval
def test_deleted_source_fans_out_in_old_order():
    text = "blue sea red"
    engine = Search.build([D("z", text), D("a", text), D("m", "blue sea old")], {"width": 2})
    i = engine.index
    rows = i.passages
    final = [D("a", text, "staff"), D("m", text), D("new", text)]
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply(["z", *final])
        assert not spy.called
    for part in (0, 1):
        assert i.passages["a", part] is rows["a", part]
        for key in ("m", "new"):
            assert i.passages[key, part].terms is rows["z", part].terms
    _compare_build(engine, final, 2)


@pytest.mark.core_logic
def test_partial_edit_retains_equal_slots():
    engine = Search.build([D("d", "red sea blue blue one two tail")], {"width": 2})
    i = engine.index
    rows, postings = i.passages, i.postings
    edit = D("d", "RED, sea red blue one two", "staff")
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply([edit])
        assert _parsed(spy) == [edit]
    assert i.passages["d", 0] is rows["d", 0]
    assert i.passages["d", 2] is rows["d", 2]
    assert i.postings["one"] is postings["one"]
    assert i.postings["blue"] is not postings["blue"]
    _compare_build(engine, [edit], 2)


@pytest.mark.plan_contract
def test_only_committed_text_is_a_source():
    i = Index([D("a", "sea"), D("empty", ""), D("gone", "red")])
    reader = i.passages
    i.apply(["gone"])
    new = [D("x", "red"), D("y", "red"), D("z", "Sea!")]
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply([D("a", "red"), new[0], "empty", D("blank", ""), *new[1:], D("a", "sea")])
        assert _parsed(spy) == new
    assert i.passages["a", 0] is reader["a", 0]
    assert list(i.postings["red"]) == [("x", 0), ("y", 0)]
    assert list(i.documents) == ["a", "x", "blank", "y", "z"]


@pytest.mark.regression
def test_inflight_readers_pin_on_first_pull():
    docs = [D("a", "red"), D("b", "red sea", quality=0.9), D("c", "red blue"), D("s", "red", "staff")]
    engine = Search.build(docs)
    i = engine.index
    expected = list(Index(docs).candidates("red sea", "public"))
    active = i.candidates("red sea", "public")
    delayed = i.candidates("red sea", "public")
    assert next(active) == expected[0]
    i.apply([D("b", "red blue", "staff"), D("c", "red sea", quality=0.1), D("n", "red")])
    middle = list(Index(i.documents.values()).candidates("red sea", "public"))
    assert next(delayed) == middle[0]
    engine.delete_group("staff")
    i.apply([D("c", "red red red red"), D("n", "sea")])
    assert list(active) == expected[1:]
    assert list(delayed) == middle[1:]
    assert list(i.candidates("red sea")) == list(Index(i.documents.values()).candidates("red sea"))


@pytest.mark.plan_contract
def test_parse_failure_after_move_rolls_back():
    i = Index([D("old", "sea"), D("keep", "blue")])
    docs, rows, terms = i.documents, i.passages, i.postings
    failure = RuntimeError("tokenizer offline")
    one, two = D("x", "first"), D("y", "second")

    def tokenize(document, settings):
        if document == two:
            raise failure
        return parse(document, settings)

    with patch("src.index.parse", side_effect=tokenize) as spy:
        with pytest.raises(RuntimeError) as caught:
            i.apply(["old", D("new", "sea"), one, two])
        assert caught.value is failure and _parsed(spy) == [one, two]
    assert i.documents is docs and i.passages is rows and i.postings is terms
    assert list(i.documents) == ["old", "keep"] and list(i.postings["sea"]) == [("old", 0)]
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply(["old", D("new", "sea"), one])
        assert _parsed(spy) == [one]
    assert i.passages["new", 0].terms is rows["old", 0].terms


@pytest.mark.regression
def test_v1_rotation_import_reopen_and_retire():
    engine = Search.open('{"version":1,"options":{"width":1},"documents":['
                         '{"doc_id":"a","text":"red sea"},{"doc_id":"b","text":"blue"},'
                         '{"doc_id":"c","text":"sea red blue"}]}')
    rotated = [D("a", "blue"), D("b", "sea red blue", "staff"), D("c", "red sea")]
    old = engine.index.passages
    with patch("src.index.parse", wraps=parse) as spy:
        engine.import_lines(json.dumps(vars(doc)) for doc in reversed(rotated))
        assert not spy.called
    assert engine.index.passages["b", 2].terms is old["c", 2].terms
    _compare_build(engine, rotated, 1)
    engine = Search.open(engine.snapshot())
    extra = D("n", "red red blue")
    moved = D("m", "sea red blue")
    with patch("src.index.parse", wraps=parse) as spy:
        engine.index.apply(["a", extra, D("c", "temporary"), moved, rotated[2], rotated[0]])
        assert _parsed(spy) == [extra]
    _compare_build(engine, [rotated[1], rotated[2], extra, moved, rotated[0]], 1)
    assert engine.delete_group("staff") == 1
    _compare_build(engine, [rotated[2], extra, moved, rotated[0]], 1)


@pytest.mark.regression
def test_stress_reinsert_mirror_then_retire():
    text = "red sea blue red"
    engine = Search.build([D("z", text), D("a", text), D("b", "blue")], {"width": 2})
    i = engine.index
    rows = i.passages
    final = [D("a", text), D("b", text, "staff"), D("z", text), D("copy", text)]
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply(iter(["z", D("a", "temp"), final[1], final[2], final[3], final[0]]))
        assert not spy.called
    for n in range(2):
        assert i.passages["z", n] is rows["z", n]
        for target in ("b", "copy"):
            assert i.passages[target, n].terms is rows["z", n].terms
    _compare_build(engine, final, 2)
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply(["a", "z", D("later", text)])
        assert not spy.called
    assert i.passages["later", 1].terms is rows["a", 1].terms
    _compare_build(engine, [final[1], final[3], D("later", text)], 2)


@pytest.mark.regression
def test_stress_reader_across_noop_and_local_edits():
    old = [D("a", "red sea sea blue"), D("b", "red sea"), D("c", "sea blue")]
    engine = Search.build(old, {"width": 2})
    i = engine.index
    rows, postings = i.passages, i.postings
    hits = list(i.candidates("red sea"))
    cursor = i.candidates("red sea")
    assert next(cursor) == hits[0]
    final = [D("a", "RED sea blue blue"), D("b", "Red sea!", "staff"), old[2]]
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply([D("b", "temp"), old[1], "c", old[2]])
        assert not spy.called and i.passages is rows and i.postings is postings
        i.apply(iter([final[1], D("a", "temp"), final[0]]))
        assert _parsed(spy) == final[:2]
    assert i.passages["a", 0] is rows["a", 0] and i.passages["b", 0] is rows["b", 0]
    assert i.postings["red"] is postings["red"] and i.postings["sea"] is not postings["sea"]
    assert list(cursor) == hits[1:]
    _compare_build(engine, final, 2)


@pytest.mark.core_logic
def test_transfer_basic_shift_after_insert():
    engine = Search.build([D("a", "red sea blue")], {"width": 1})
    i = engine.index
    rows = i.passages
    edit = D("a", "red new SEA blue")
    with patch("src.index.parse", wraps=parse) as spy:
        assert i.apply([edit], align=True) is None
        assert _parsed(spy) == [edit]
    assert i.passages["a", 0] is rows["a", 0]
    for n in (1, 2):
        assert i.passages["a", n+1].terms is rows["a", n].terms
    _compare_build(engine, [edit], 1)


@pytest.mark.core_logic
def test_transfer_sacrifice_equal_slot_for_longer_run():
    old = [D("a", "sea red red"), D("b", "sea blue")]
    engine = Search.build(old, {"width": 1})
    i = engine.index
    rows, postings = i.passages, i.postings
    final = [D("a", "red red blue", "staff"), D("b", "sea red red")]
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply(iter(reversed(final)), align=True)
        assert _parsed(spy) == final[:1]
    for n in (0, 1):
        assert i.passages["a", n].terms is rows["a", n+1].terms
    assert i.passages["a", 1] is not rows["a", 1]
    assert i.passages["b", 1].terms is rows["a", 1].terms
    assert i.postings["red"] is not postings["red"]
    _compare_build(engine, final, 1)


@pytest.mark.plan_contract
def test_transfer_distance_then_target_order():
    engine = Search.build([D("a", "red red"), D("b", "sea blue"), D("c", "red sea red")],
                          {"width": 1})
    i = engine.index
    rows = i.passages
    final = [D("a", "new red"), D("b", "blue sea"), D("c", "new red new")]
    i.apply(final, align=True)
    assert i.passages["a", 1] is rows["a", 1]
    assert i.passages["b", 0].terms is rows["b", 1].terms
    assert i.passages["b", 1].terms is not rows["b", 0].terms
    assert i.passages["c", 1].terms is rows["c", 0].terms
    _compare_build(engine, final, 1)


@pytest.mark.regression
def test_transfer_retry_preserves_source_and_reader():
    engine = Search.build([D("x", "red sea blue red"), D("y", "red sea old tail")], {"width": 2})
    i = engine.index
    rows, postings = i.passages, i.postings
    cursor = i.candidates("red sea")
    expected = list(i.candidates("red sea"))
    assert next(cursor) == expected[0]
    final = [D("y", "red sea blue red"), D("x", "BLUE red"), D("new", "blue red")]
    changes = ["x", D("x", "temp"), *final]
    error = RuntimeError("unavailable")

    def interrupted(document, settings):
        if document == final[-1]:
            raise error
        return parse(document, settings)

    with patch("src.index.parse", side_effect=interrupted) as spy:
        with pytest.raises(RuntimeError) as caught:
            i.apply(iter(changes), align=True)
        assert caught.value is error and _parsed(spy) == final[1:]
    assert i.passages is rows and i.postings is postings
    with patch("src.index.parse", wraps=parse) as spy:
        i.apply(iter(changes), align=True)
        assert _parsed(spy) == final[1:]
    assert i.passages["y", 0].terms is rows["x", 0].terms
    assert i.passages["x", 0].terms is rows["x", 1].terms
    assert i.passages["new", 0].terms is not rows["x", 1].terms
    assert list(cursor) == expected[1:]
    _compare_build(engine, final, 2)
    before = i.passages
    i.apply([D("x", "new row blue red")])
    assert i.passages["x", 1].terms is not before["x", 0].terms


@pytest.mark.core_logic
def test_transfer_exhaustive_alignment_identity():
    from itertools import combinations, product
    strings = [seq for n in range(4) for seq in product(("red", "sea"), repeat=n)]
    for old, new in product(strings, repeat=2):
        # Enumerate equal subsequences by deleting arbitrary positions on both sides.
        plans = []
        for size in range(min(len(old), len(new)) + 1):
            for src in combinations(range(len(old)), size):
                for dst in combinations(range(len(new)), size):
                    pairs = tuple(zip(dst, src))
                    if all(new[d] == old[s] for d, s in pairs):
                        plans.append((-size, sum(abs(d-s) for d, s in pairs), pairs))
        selected = dict(min(plans)[2])
        i = Search.build([D("a", " ".join(old))], {"width": 1}).index
        rows = i.passages
        parsed = []

        def capture(document, settings):
            batch = parse(document, settings)
            parsed.extend(batch)
            return batch

        with patch("src.index.parse", side_effect=capture) as spy:
            i.apply([D("a", " ".join(new) + "!")], align=True)
            assert spy.call_count == 1
        assert list(i.passages) == [("a", n) for n in range(len(new))]
        for d in range(len(new)):
            row = i.passages["a", d]
            assert row == parsed[d]
            if d not in selected:
                assert row is parsed[d], (old, new, d)
            elif d == selected[d]:
                assert row is rows["a", d], (old, new, d)
            else:
                assert row.terms is rows["a", selected[d]].terms, (old, new, d)


@pytest.mark.core_logic
def test_transfer_repeated_window_at_limit():
    engine = Search.build([D("a", "sea " + "red " * 95)], {"width": 1})
    i = engine.index
    rows = i.passages
    edit = D("a", "red " * 95 + "blue")
    i.apply([edit], align=True)
    assert all(i.passages["a", n].terms is rows["a", n+1].terms for n in range(95))
    _compare_build(engine, [edit], 1)
