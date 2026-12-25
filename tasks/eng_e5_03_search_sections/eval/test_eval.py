import pytest
import json
from math import log
from src.config import Settings
from src.models import Document as D, Passage
from src.parser import parse
from src.service import Search
from src.scoring import score

ON = {"sections": True, "width": 2}


@pytest.mark.plan_contract
def test_options():
    assert Settings.load({**ON,"other":1}).export() == ON
    assert Settings.load(ON).sections is True
    for bad in (1, None, "false"):
        with pytest.raises(ValueError, match="^sections$"):
            Settings.load({"sections":bad})
        with pytest.raises(ValueError, match="^sections$"):
            Settings(sections=bad)
    with pytest.raises(ValueError, match="^width$"):
        Settings.load({"sections":1, "width":0})


@pytest.mark.retrieval
def test_section_boundaries():
    doc = D("d","intro\r\n## orphan\n##  Sea Map  \nA B c\n##   \nNew")
    assert parse(doc, Settings.load(ON)) == [
        Passage("d",0,("intro",)), Passage("d",1,("a","b"),"Sea Map"),
        Passage("d",2,("c",),"Sea Map"), Passage("d",3,("new",))]


@pytest.mark.retrieval
def test_literal_markers():
    doc = D("d","## Guide\n### Deep\n ## Indent\n##\tTab\n## End")
    rows = parse(doc, Settings.load({"sections":True}))
    assert rows == [Passage("d",0,("deep","indent","tab"),"Guide")]


@pytest.mark.core_logic
def test_posting_counts():
    i = Search.build([D("d","## Go GO FAQ\ngo go north")], ON).index
    assert i.postings["go"] == {("d",0):3, ("d",1):1}
    assert i.vocabulary("fa") == [("faq",2)]
    assert i.stats() == {"documents":1,"passages":2,"terms":3,"tokens":3}
    assert i.average_length == 1.5


@pytest.mark.core_logic
def test_score_signals():
    i = Search.build([D("d","## Oak oak\noak leaf",quality=0.5)], ON).index
    hit, = i.candidates("oak OAK miss")
    lexical = log(4/3) * 2 * 2.2 / 3.2
    assert hit.score == pytest.approx(0.7 * lexical + 0.2 * 0.5 + 0.05 + 0.35 / 2)
    assert score(i, i.passages["d",0], ()) == pytest.approx(0.05)


@pytest.mark.plan_contract
def test_ranking_roundtrip():
    engine = Search.build([D("b","wind"), D("t","## Wind\nrain","team")], ON)
    raw = engine.snapshot()
    assert json.loads(raw)["options"] == ON
    loaded = Search.open(raw)
    hit, = loaded.search("wind", limit=1)
    assert (hit.doc_id, hit.label, hit.snippet) == ("t","Wind","rain")
    lexical = log(1.2)  # N=df=2, tf=1, length=average=1
    coverage = (hit.score - 0.35 - 0.7 * lexical) / 0.2
    assert coverage == pytest.approx(1.0)
    assert hit.score == pytest.approx(0.7 * lexical + 0.2 * 1.0 + 0.35)
    assert loaded.search("wind","team") == [hit]
    assert loaded.search("wind","public")[0].score == pytest.approx(0.7 * log(1.2) + 0.2)
    assert loaded.search("wind") == engine.search("wind")


@pytest.mark.core_logic
def test_replace_and_delete():
    engine = Search.build([D("a","## Old\none")], ON)
    engine.import_lines([json.dumps({"doc_id":"a","text":"## Fresh\nnew page"})])
    assert engine.search("old") == []
    assert [h.snippet for h in engine.search("fresh")] == ["new page"]
    engine.index.apply(["a"])
    assert engine.index.vocabulary() == []


@pytest.mark.regression
def test_legacy_mode():
    engine = Search.build([D("d","## Map\nNorth")], {"width":2,"sections":False})
    raw = engine.snapshot()
    assert json.loads(raw)["options"] == {"width":2}
    hit, = Search.open(raw).search("map")
    assert (hit.snippet, hit.label) == ("map north","")

@pytest.mark.core_logic
def test_multiple_title_matches():
    engine = Search.build([D("d", "## Oak Oak River\nleaf")], ON)
    hit, = engine.search("oak OAK river leaf absent")
    lexical = 3 * log(4 / 3)  # 三个命中词均为 tf=1，长度等于均长。
    expected = 0.7 * lexical + 0.2 * (3 / 4) + 0.35 * (2 / 4)
    assert hit.score == pytest.approx(expected, abs=1e-12)


@pytest.mark.core_logic
def test_unequal_body_length_scores():
    engine = Search.build([D("d", "## Sky\none two three")], ON)
    hits = engine.search("sky")
    assert [hit.part for hit in hits] == [1, 0]
    # 两片 df=N=2，正文均长 1.5；短片与长片的 BM25 长度项分别为 0.9 和 1.5。
    for hit, norm in zip(hits, (0.9, 1.5)):
        lexical = log(1.2) * 2.2 / (1 + norm)
        assert hit.score == pytest.approx(0.7 * lexical + 0.2 + 0.35, abs=1e-12)


CURATED = {**ON, "diverse": True}


@pytest.mark.plan_contract
def test_diverse_option_requires_sections():
    assert Settings.load(CURATED).export() == CURATED
    assert Settings.load({**ON, "diverse": False}).export() == ON
    for options in ({"diverse": True}, {**ON, "diverse": 1}, {**ON, "diverse": None}):
        for construct in (Settings.load, lambda opts: Settings(**opts)):
            with pytest.raises(ValueError, match="^diverse$"):
                construct(options)
    with pytest.raises(ValueError, match="^sections$"):
        Settings.load({"sections": 0, "diverse": 1})
    old = Search.build([D("x", "## Sea\none two three")], ON)
    assert len(Search.open(old.snapshot()).search("sea")) == 2


@pytest.mark.core_logic
def test_cross_piece_score_and_lead_tie():
    doc = D("d", "## Oak Oak\nrain pad wind pad")
    engine = Search.build([doc], CURATED)
    query = "wind oak rain WIND fog"
    hits = engine.search(query)
    assert [(h.part, h.snippet, h.label) for h in hits] == [(1, "wind pad", "Oak Oak")]
    # Both pieces match two distinct words, but the section matches three.
    base = 0.7 * (log(2) + log(1.2)) + 0.35 / 4
    assert hits[0].score == pytest.approx(base + 0.2 * 3 / 4, abs=1e-12)
    i = engine.index
    assert score(i, i.passages["d", 1], ("wind", "oak", "rain", "fog")) == pytest.approx(
        base + 0.2 * 2 / 4, abs=1e-12)
    assert i.vocabulary("oak") == [("oak", 2)]
    assert i.stats() == {"documents": 1, "passages": 2, "terms": 4, "tokens": 4}
    assert engine.batch(["", "missing"]) == [[], []]


@pytest.mark.retrieval
def test_boundaries_survive_identical_flattened_passages():
    docs = [D("same", "## Help\nred x\n## Help\nblue y"),
            D("blank", "red x\n##   \nblue y"), D("bridge", "## Red\nblue")]
    engine = Search.build(docs, CURATED)
    before = list(engine.index.passages.values())
    assert [h.doc_id for h in engine.search("red blue")] == ["bridge"]
    engine.import_lines([json.dumps({"doc_id": "same", "text": "## Help\nred x blue y"})])
    assert list(engine.index.passages.values()) == before
    assert [h.doc_id for h in engine.index.candidates("red blue")] == ["same", "bridge"]
    assert Search.open(engine.snapshot()).search("red blue") == engine.search("red blue")


@pytest.mark.plan_contract
def test_group_gates_evidence_but_not_bm25():
    engine = Search.build([D("a", "red", "staff"), D("b", "red", quality=1),
                           D("c", "blue")], CURATED)
    assert engine.search("red blue absent") == []
    hits = engine.search("red blue absent", "staff")
    assert [h.doc_id for h in hits] == ["a"]
    assert hits[0].score == pytest.approx(0.7 * log(4 / 2.5) + 0.2 / 3, abs=1e-12)
    assert [h.doc_id for h in engine.search("red")] == ["b"]


@pytest.mark.core_logic
def test_global_pool_precedes_limit():
    docs = [D("a", "## Go\nShared!\n## Spare\ngo", quality=1),
            D("b", "## GO\nshared")]
    engine = Search.build(docs, CURATED)
    candidates = list(engine.index.candidates("go"))
    assert [(h.doc_id, h.part, h.snippet) for h in candidates] == [
        ("a", 1, "go"), ("b", 0, "shared")]
    assert engine.search("go") == candidates[::-1]
    assert engine.search("go", limit=1) == [candidates[1]]
    assert engine.batch(["go", "GO"], limit=0) == [[], []]
    assert Search.build(docs, ON).search("go", limit=1)[0].doc_id == "a"


@pytest.mark.core_logic
def test_best_total_switches_shared_examples():
    engine = Search.build([D("a", "## Go\ngo x\n## Go\ngo y", quality=1),
                           D("b", "## Go\ngo x\n## Plain\ngo y")], CURATED)
    # Both perfect assignments exist. Giving x to a forces b to lose its title signal.
    assert [(h.doc_id, h.part) for h in engine.search("go")] == [("a", 1), ("b", 0)]


@pytest.mark.plan_contract
def test_nomination_order_is_first_evidence_not_lead():
    engine = Search.build([D("z", "## Help\nred x blue blue"),
                           D("a", "## Help\nred red blue y")], CURATED)
    hits = list(engine.index.candidates("red blue"))
    assert [(h.doc_id, h.part) for h in hits] == [("z", 1), ("a", 0)]
    assert hits[0].score == hits[1].score
    assert engine.search("red blue") == hits


@pytest.mark.core_logic
def test_tie_uses_encounter_order_and_integer_utility():
    engine = Search.build([D("z", "## Go\nX\n## Go\ny"),
                           D("a", "## Go\nx\n## Go\nY")], CURATED)
    assert [(h.doc_id, h.part) for h in engine.search("go")] == [("z", 0), ("a", 1)]
    # The later manual scores 1e-7 higher, within the same micro-point bucket.
    near = Search.build([D("z", "## Go\nx"), D("a", "## Go\nx", quality=0.000001)], CURATED)
    hits = near.search("go")
    assert [h.doc_id for h in hits] == ["z"]
    assert hits[0].score == pytest.approx(0.7 * log(1.2) + 0.55, abs=1e-12)


@pytest.mark.core_logic
def test_section_coverage_decides_duplicate_winner():
    engine = Search.build([D("a", "## Basic\nred blue\n## Full\nred blue green pad\n## Else\ngreen pad")], CURATED)
    hits = engine.search("red blue green")
    assert [(h.part, h.label, h.snippet) for h in hits] == [(1, "Full", "red blue")]


def _check_portfolio(engine, docs):
    from itertools import combinations

    # Each section here has exactly one matching piece. Enumerate all legal
    # subsets of the ordinary retrieval stream as an independent selection oracle.
    ordinary = Search.build(docs, ON)
    for group in (None, "public", "team"):
        pool = list(ordinary.index.candidates("go", group))
        best = (0, 0, ())
        expected = []
        for size in range(1, len(docs) + 1):
            for indices in combinations(range(len(pool)), size):
                chosen = [pool[j] for j in indices]
                if len({h.doc_id for h in chosen}) < size or len({h.snippet for h in chosen}) < size:
                    continue
                key = size, sum(round(h.score * 1_000_000) for h in chosen), tuple(-j for j in indices)
                if key > best:
                    best, expected = key, chosen
        assert list(engine.index.candidates("go", group)) == expected
        ranked = sorted(expected, key=lambda h: -h.score)
        assert engine.batch(["GO", "go go"], group, limit=2) == [ranked[:2], ranked[:2]]


@pytest.mark.regression
def test_selection_differential_across_rebuilds():
    docs = [D("a", "## Go\ngo x\n## Note\ngo y", quality=0.7),
            D("b", "## Go\ngo y\n## Note\ngo z"),
            D("c", "## Go\ngo x", "team"),
            D("d", "## Go\ngo z\n## Note\ngo w", "team", 0.3)]
    engine = Search.build(docs, CURATED)
    _check_portfolio(engine, docs)
    docs[1] = D("b", "## Go\ngo w\n## Note\ngo x\n## Go\ngo y")
    docs.append(D("e", "## Go\ngo y", quality=0.1))
    engine.import_lines(json.dumps(vars(doc)) for doc in (docs[1], docs[-1]))
    _check_portfolio(engine, docs)
    assert json.loads(engine.snapshot())["options"] == CURATED
    loaded = Search.open(engine.snapshot())
    _check_portfolio(loaded, docs)
    assert loaded.delete_group("team") == 2
    _check_portfolio(loaded, [doc for doc in docs if doc.group != "team"])
