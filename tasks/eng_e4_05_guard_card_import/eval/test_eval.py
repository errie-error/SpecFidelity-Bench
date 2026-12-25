import pytest

from src.engine import Studio
from src.model import Choice, Job, Rule
from src.policy import Policy

from src.table import load, parse_row

pack = dict(group=" g ", team=" red ", tools=[" ink ", "ink", "Ink"], permit=True)


@pytest.mark.regression
def test_archive():
    p = Policy(iter([" #旧", " ", " a | s | t | Y ", "b|s|t|allow", "a|s|t|N"]))
    assert p.export() == ["a|s|t|deny", "b|s|t|allow"]
    assert p.decide(Job("t", "s", "t")) == Choice(False, "listed", "a")
    assert p.decide(Job("t", "s", "preview")) == Choice(True, "sample")


@pytest.mark.regression
def test_legacy_diagnostics():
    assert parse_row(" # hi") is None
    for row, code in [("a| |t|N", "columns"), ("a|s|t|y", "effect")]:
        with pytest.raises(ValueError, match=f"^row 3: {code}$"):
            load(["", "#", row])


@pytest.mark.retrieval
def test_expand():
    p = Policy(iter([pack]))
    assert p.export() == ["g:1|red|ink|allow", "g:2|red|Ink|allow"]
    assert load(p.export()) == (Rule("g:1", "red", "ink", "allow"),
                                Rule("g:2", "red", "Ink", "allow"))


@pytest.mark.core_logic
def test_slot_collision():
    rows = ["g:2|x|a|N", pack, dict(pack, tools=["Ink"], permit=False)]
    assert Policy(rows).export() == ["g:2|red|Ink|allow", "g:1|red|Ink|deny"]
    p = Policy(rows + ["g:2|red|Ink|Y"])
    assert p.export() == ["g:2|red|Ink|allow", "g:1|red|Ink|deny"]
    assert p.decide(Job("n", "red", "Ink")).key == "g:2"


@pytest.mark.plan_contract
def test_validate():
    for row, code in [(None, "format"), (dict(pack, extra=1), "schema"),
                      (dict(pack, group=" #x", team=""), "group"), (dict(pack, team="a|b"), "team"),
                      (dict(pack, tools=["a", 3], permit=1), "tools"), (dict(pack, permit=0), "permit")]:
        with pytest.raises(Exception) as caught:
            load(["#", row, "bad"])
        assert isinstance(caught.value, ValueError)
        assert str(caught.value) == f"row 2: {code}"


@pytest.mark.regression
def test_atomic_reload():
    p = Policy(["a|red|ink|N"])
    with pytest.raises(ValueError, match="^row 2: tools$"):
        p.reload([pack, dict(pack, tools=[])])
    assert p.export() == ["a|red|ink|deny"]


@pytest.mark.core_logic
def test_preview_delta():
    p = Policy(["g:2|red|Ink|N", "k|a|b|Y"])
    j = Job("q", "red", "Ink")
    old = Choice(False, "listed", "g:2")
    assert p.compare([pack], [j]) == [("q", old, Choice(True, "listed", "g:2"))]
    assert p.decide(j) == old
    assert p.reload([pack]) == {"added": ["g:1"], "removed": ["k"], "updated": ["g:2"]}

@pytest.mark.core_logic
def test_handwritten_override_keeps_slot():
    rows = [pack, "tail|blue|ink|Y", "g:1|red|ink|N"]
    policy = Policy(iter(rows))
    assert policy.export() == ["g:1|red|ink|deny", "g:2|red|Ink|allow",
                               "tail|blue|ink|allow"]
    assert policy.decide(Job("q", "red", "ink")) == Choice(False, "listed", "g:1")


@pytest.mark.core_logic
def test_parallel_edits_merge_by_business_item():
    moved = dict(pack, team="blue", tools=["pen", "Ink"])
    transfer = {"base": [pack], "next": [moved]}
    block = {"base": [pack], "next": [dict(pack, permit=False)]}
    for first, second in [(transfer, block), (block, transfer)]:
        rows = [pack, first, second, first, second]
        p = Policy(iter(rows))
        assert p.export() == ["g:1|blue|pen|deny", "g:2|blue|Ink|deny"]
        assert p.decide(Job("t", "blue", "pen")) == Choice(False, "listed", "g:1")


@pytest.mark.retrieval
def test_snapshot_shrink_is_scoped():
    short = dict(pack, tools=["ink", " ink "])
    rows = ["g:20|x|a|Y", pack, "g:2|red|Ink|Y", "g:3|x|b|N", "g:02|x|c|Y"]
    assert len(load(rows + [short])) == 5
    batch = {"base": [pack], "next": [short]}
    assert Policy(rows + [batch, batch]).export() == [
        "g:20|x|a|allow", "g:1|red|ink|allow", "g:3|x|b|deny", "g:02|x|c|allow"]


@pytest.mark.regression
def test_recreated_slot_changes_preview_only():
    p = Policy([pack, "backup|red|ink|N"])
    original = p.export()
    rows = original + [{"base": [original[0]], "next": []}, pack]
    job = Job("q", "red", "ink")
    assert p.compare(iter(rows), [job]) == [
        ("q", Choice(True, "listed", "g:1"), Choice(False, "listed", "backup"))]
    assert p.export() == original
    assert p.reload(iter(rows)) == {"added": [], "removed": [], "updated": []}
    assert p.export() == original[1:] + original[:1]
    assert p.decide(job) == Choice(False, "listed", "backup")


@pytest.mark.plan_contract
def test_stale_batch_conflicts_are_atomic():
    initial = ["a|red|ink|Y"]
    moved = ["a|red|pen|Y"]
    for local, base, incoming in [
        (["a|blue|ink|Y"], initial, moved),  # 同一投放项的两个分量
        ([], initial, moved),
        (moved, initial, []),
        (moved, [], initial),
    ]:
        p = Policy(["old|x|y|Y"])
        rows = ["# import", {"base": [], "next": local},
                {"base": base, "next": [pack, *incoming]}]
        with pytest.raises(ValueError, match="^row 3: conflict$"):
            p.reload(iter(rows))
        assert p.export() == ["old|x|y|allow"]


@pytest.mark.core_logic
def test_unchanged_baseline_does_not_resurrect():
    base = ["g:1|red|ink|Y", "g:2|red|Ink|allow"]
    local = [pack, {"base": base[:1], "next": []}, "g:2|blue|Ink|N"]
    batch = {"base": base, "next": ["#noop", pack, "extra|red|ink|N"]}
    assert Policy(local + [batch, batch]).export() == ["g:2|blue|Ink|deny", "extra|red|ink|deny"]


@pytest.mark.plan_contract
def test_snapshot_diagnostics_precede_conflict():
    def stream(batch):
        yield "#"
        yield "g:1|blue|t|Y"
        yield batch
        pytest.fail("consumed rows after first error")

    for base, new, code in [
        ((), None, "base"), (["bad"], None, "columns"), ([], "bad", "next"),
        ([], [pack, dict(pack, tools=[])], "tools"),
        ([{"base": [], "next": []}], [], "schema"), ([], [None], "format"),
        ([], [pack, "z|a|b|maybe"], "effect"),
    ]:
        with pytest.raises(ValueError, match=f"^row 3: {code}$"):
            load(stream({"base": base, "next": new}))


@pytest.mark.regression
def test_resume_from_every_export_boundary():
    from copy import deepcopy

    first = "g:1|red|ink|allow"
    second = "g:2|red|Ink|allow"
    rows = [pack, "g:1|red|ink|N", "keep|red|preview|N",
            {"base": [pack], "next": [dict(pack, tools=["paint"])]},
            {"base": [second], "next": [second, "new|x|t|Y"]},
            {"base": ["g:1|red|paint|N"], "next": []},
            {"base": [], "next": [second, pack, first]}, "new|x|t|N"]
    untouched = deepcopy(rows)
    expected = ["keep|red|preview|deny", "new|x|t|deny", second, first]
    for split in range(len(rows) + 1):
        checkpoint = Policy(iter(rows[:split])).export()
        restored = Policy(iter(checkpoint + rows[split:]))
        assert restored.export() == expected
        assert load(restored.export()) == load(expected)
    assert rows == untouched


@pytest.mark.core_logic
def test_batch_delta_uses_live_and_normalized_order():
    p = Policy(["x|x|a|Y", "g:2|red|Ink|Y", "z|z|a|N", "g:1|red|ink|Y"])
    batch = {"base": ["z|z|a|N", pack, "x|x|a|Y"],
             "next": ["t|a|b|Y", dict(pack, permit=False), "s|a|c|N", "t|b|c|N"]}
    assert p.reload(p.export() + [batch]) == {
        "added": ["t", "s"], "removed": ["x", "z"], "updated": ["g:2", "g:1"]}
    assert p.export() == ["g:2|red|Ink|deny", "g:1|red|ink|deny", "t|b|c|deny", "s|a|c|deny"]


@pytest.mark.regression
def test_stress_numbered_tail_reintroduced_by_export():
    tools = [f"t{i}" for i in range(1, 13)]
    full = dict(pack, tools=[name for t in tools for name in (t, f" {t} ")])
    short = dict(pack, tools=tools[:9])
    rows = ["g:10|x|t|N", "g:010|x|t|N", full, short]
    p = Policy(rows)
    assert p.export()[0] == "g:10|red|t10|allow"
    trim = {"base": [full], "next": [short]}
    assert p.reload(p.export() + [trim, trim]) == {
        "added": [], "removed": ["g:10", "g:11", "g:12"], "updated": []}
    restore = {"base": [short], "next": [full]}
    expected = ["g:010|x|t|deny"] + [f"g:{i}|red|t{i}|allow" for i in range(1, 13)]
    assert Policy(iter(p.export() + [restore])).export() == expected
    assert Policy(rows + [trim, restore]).export() == expected


@pytest.mark.regression
def test_stress_interleaved_edits_delete_and_readd():
    initial = ["a|r|t|Y", "b|r|t|N", "c|r|t|N"]
    p = Policy(initial)
    rows = p.export() + ["a|r|t|N", "c|r|u|N",
                         {"base": initial, "next": ["c|r|t|Y", "a|r|u|Y"]},
                         {"base": [], "next": [initial[1], "d|r|t|Y"]}]
    assert p.compare(iter(rows), [Job("q", "r", "t")]) == [
        ("q", Choice(True, "listed", "a"), Choice(False, "listed", "b"))]
    assert p.reload(iter(rows)) == {"added": ["d"], "removed": [], "updated": ["a", "c"]}
    assert p.export() == ["a|r|u|deny", "c|r|u|allow", "b|r|t|deny", "d|r|t|allow"]


def _sync(base, incoming):
    return {"base": base, "next": incoming, "order": "merge"}


def _cards(keys):
    return [f"{key}|r|t|Y" for key in keys]


@pytest.mark.regression
def test_transfer_basic_sync_preview_and_install():
    base = ["a|r|t|Y", "b|r|t|N"]
    p = Policy(base)
    rows = base + [_sync(base, base[::-1])]
    assert p.compare(rows, [Job("q", "r", "t")]) == [
        ("q", Choice(True, "listed", "a"), Choice(False, "listed", "b"))]
    assert p.export() == ["a|r|t|allow", "b|r|t|deny"]
    assert p.reload(rows) == {"added": [], "removed": [], "updated": []}
    assert p.export() == ["b|r|t|deny", "a|r|t|allow"]


@pytest.mark.core_logic
def test_transfer_opposite_ends_and_retarget():
    # The a,b priority becomes relevant only after the incoming tool change.
    base = ["a|r|u|Y", *_cards("bcd")]
    local = [base[1], "a|r|u|N", *base[2:]]
    batch = _sync(base, _cards("abdc"))
    p = Policy(local + [batch])
    assert p.export() == ["b|r|t|allow", "a|r|t|deny", "d|r|t|allow", "c|r|t|allow"]
    assert Policy(p.export() + [batch]).export() == p.export()
    assert p.decide(Job("x", "r", "t")) == Choice(True, "listed", "b")


@pytest.mark.core_logic
def test_transfer_global_slot_tie_after_pack_shrink():
    from copy import deepcopy

    x, y = "x|s|paint|N", "y|s|preview|Y"
    first = "g:1|red|ink|Y"
    new = "n|red|ink|N"
    p = Policy([pack, x, y])
    batch = _sync([pack, x, y], [y, new, dict(pack, tools=["ink"]), x, first])
    rows = p.export() + [batch]
    snapshot = deepcopy(rows)
    assert p.reload(iter(rows)) == {"added": ["n"], "removed": ["g:2"], "updated": []}
    assert p.export() == ["x|s|paint|deny", "y|s|preview|allow", "n|red|ink|deny",
                          "g:1|red|ink|allow"]
    assert rows == snapshot
    # Removing the blocker in a legacy batch restores the packed card's first hit.
    suffix = [{"base": [new], "next": []}, pack]
    assert load(p.export() + suffix) == load(rows + suffix)
    assert Policy(rows + suffix).decide(Job("q", "red", "ink")).key == "g:1"


@pytest.mark.plan_contract
def test_transfer_priority_cycles_and_error_precedence():
    p = Policy([pack])
    before = p.export()
    local = _cards("bac")
    base, incoming = _cards("abc"), _cards("acb")

    def stream(batch):
        yield from local
        yield batch
        pytest.fail("read past rejected sync")

    for batch, code in [
        (_sync(base, incoming), "order"),  # b<a, a<c, c<b
        (_sync(_cards("ac"), _cards("abc")), "order"),  # b added twice
        (_sync(base + ["d|r|t|Y"], incoming + ["d|r|t|N"]), "conflict"),
        (_sync(base, incoming + [dict(pack, permit=1)]), "permit"),
        (_sync(base, [_sync([], [])]), "schema"),
        (dict(_sync(base, incoming), order=True), "schema"),
    ]:
        with pytest.raises(ValueError, match=f"^row 4: {code}$"):
            p.reload(stream(batch))
        assert p.export() == before
    # Removing c from this target breaks the cycle, without deleting its slot.
    assert [r.key for r in load(local + [_sync(base, _cards("a") + ["c|s|t|Y"] + _cards("b"))])] == [
        "b", "a", "c"]


@pytest.mark.core_logic
def test_transfer_all_small_priority_merges():
    from itertools import permutations

    # Independent oracle: try complete candidate tables in L3 lexical order.
    # Shared keys start in abc; an inversion by either editor must survive.
    for local in permutations("abcl"):
        for incoming in permutations("abcn"):
            def valid(table):
                common = "".join(k for k in table if k in "abc")
                for a, b in ("ab", "ac", "bc"):
                    inverted = local.index(a) > local.index(b) or incoming.index(a) > incoming.index(b)
                    if (common.index(a) > common.index(b)) != inverted:
                        return False
                for extra, source in [("l", local), ("n", incoming)]:
                    before = set(source[:source.index(extra)])
                    if set(table[:table.index(extra)]) & set("abc") != before:
                        return False
                return True

            best = next((t for t in permutations(local + ("n",)) if valid(t)), None)
            rows = _cards(local) + [_sync(_cards("abc"), _cards(incoming))]
            if best is None:
                with pytest.raises(ValueError, match="^row 5: order$"):
                    load(rows)
            else:
                assert tuple(r.key for r in load(rows)) == best, (local, incoming)
