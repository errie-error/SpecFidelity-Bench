import pytest

from src.api import Gateway


def req(**changes):
    return dict({"tenant": "acme", "model": "default", "prompt": "hi"}, **changes)


def ok(provider, prompt):
    return 200, {"text": prompt.upper(), "inputs": 3, "outputs": 2}

from copy import deepcopy
from src.config import load, dump

OLD = {"routes": {" z ": [" b", "a", "b"], "m": "c"},
       "aliases": {"y": "z", " x ": " z "}, "refill": 0}
NEW = {"version": 2, "models": [
    {"id": "z", "chain": ["b", "a"], "aka": ["x", "y"]},
    {"id": "m", "chain": ["c"], "aka": []}],
    "limits": {"burst": 10, "per_second": 0}}


@pytest.mark.plan_contract
def test_canonical_dump():
    assert dump(load(OLD)) == NEW
    assert dump(load(OLD | {"version": 1})) == NEW


@pytest.mark.retrieval
def test_version_gate():
    for v in (True, 2.0, "2", 0, None):
        with pytest.raises(ValueError, match="^version$"):
            load(OLD | {"version": v})


@pytest.mark.core_logic
def test_v2_only():
    raw = OLD | {"version": 2, "models": [{"id": " q", "chain": ["p", " p"]}]}
    assert load(raw) == load({"routes": {"q": "p"}})


@pytest.mark.core_logic
def test_fixed_point():
    for old in (None, OLD, {"routes": {}}):
        snap = dump(load(old))
        assert snap["version"] == 2
        assert dump(load(snap)) == snap
        assert load(snap) == load(old)


@pytest.mark.plan_contract
def test_reject_bad_catalog():
    a, b = NEW["models"]
    for update in ({"models": [a, a]}, {"models": [a, b | {"aka": [" z"]}]},
                   {"models": [a | {"aka": ["b"]}, b | {"id": "b"}]},
                   {"models": [a | {"aka": ["x", " x"]}]}, {"models": [{"id": "q"}]},
                   {"models": [b | {"chain": "c"}]}, {"limits": {"burst": True}}):
        with pytest.raises(ValueError):
            load(NEW | update)


@pytest.mark.regression
def test_old_runtime():
    for raw in (OLD, OLD | {"version": 1}):
        g = Gateway(raw)
        send = lambda p, q: (503, {}) if p == "b" else ok(p, q)
        assert g.handle(req(model="x", units=10), send, 0)["provider"] == "a"
        assert g.handle(req(model="m"), send, 99) == {
            "status": 429, "error": "rate_limit", "retry_after": None}
    with pytest.raises(ValueError, match="alias"):
        load(OLD | {"aliases": {"x": "unknown"}})


@pytest.mark.regression
def test_detached_snapshot():
    raw = deepcopy(NEW)
    settings = load(raw)
    assert raw == NEW
    snap = dump(settings)
    snap["models"][0]["chain"].clear()
    assert raw == NEW and dump(settings) == NEW

@pytest.mark.plan_contract
def test_empty_provider_chain():
    with pytest.raises(ValueError):
        load({"version": 2, "models": [{"id": "m", "chain": []}]})


@pytest.mark.plan_contract
def test_same_record_alias_collision():
    with pytest.raises(ValueError):
        load({"version": 2, "models": [{"id": "m", "chain": ["p"], "aka": [" m "]}]})


@pytest.mark.retrieval
def test_catalog_limit_domain():
    for limits in ({"per_second": -2}, {"per_second": False}, {"per_second": 1.5},
                   {"burst": 0}, {"burst": "5"}, None):
        with pytest.raises(ValueError):
            load({"version": 2, "models": [], "limits": limits})


@pytest.mark.core_logic
def test_catalog_container_and_names():
    item = {"id": "m", "chain": ["p"]}
    for models in (None, {}, [None], [{"chain": ["p"]}], [item | {"id": " "}],
                   [item | {"chain": ["p", " "]}], [item | {"chain": [1]}],
                   [item | {"aka": "x"}], [item | {"aka": [None]}]):
        with pytest.raises(ValueError):
            load({"version": 2, "models": models})
    with pytest.raises(ValueError):
        load({"version": 2, "routes": {"m": "p"}})


def migrate(raw, redirects):
    from src import config
    assert callable(getattr(config, "migrate", None)), "missing config.migrate"
    return config.migrate(raw, redirects)


def moves(*pairs):
    return [{"from": old, "to": new} for old, new in pairs]


@pytest.mark.core_logic
def test_convergent_archive_replay():
    raw = {"routes": {"gone": ["p", " q", "p"], "other": "s", "live": ["p", "q"]},
           "aliases": {"old": "gone", "current": "live"}, "refill": 0, "capacity": 3}
    log = moves((" first ", "old"), ("old", "live"), ("first", "middle"),
                ("gone", " middle "), ("middle", "current"), ("first", "old"))
    expected = {"version": 2, "limits": {"burst": 3, "per_second": 0}, "models": [
        {"id": "live", "chain": ["p", "q"], "aka": ["current", "first", "gone", "middle", "old"]},
        {"id": "other", "chain": ["s"], "aka": []}]}
    before = deepcopy((raw, log))
    result = migrate(raw, log)
    assert result == expected
    assert migrate(result, log[::-1]) == dump(load(result)) == expected
    assert migrate(raw, log[::-1]) == expected
    result["models"][0]["chain"].clear()
    result["models"][0]["aka"].clear()
    assert (raw, log) == before


@pytest.mark.regression
def test_migration_live_traffic():
    raw = {"routes": {"a": ["p", "q"], "b": ["p", "q"], "c": ["p", "q"], "d": "r"},
           "aliases": {"default": "a", "fast": "b"}, "capacity": 5, "refill": 2}
    log = moves(("a", "fast"), ("b", "c"), ("ancient", "default"))
    calls = [("default", 2, 0), ("d", 3, 0), ("b", 3, 0), ("fast", 2, 1),
             ("a", 1, 1), ("c", 2, 2), ("ancient", 1, 3)]

    def run(snapshot, migrated):
        g = Gateway(snapshot)
        replies = []
        for model, units, now in calls:
            if model == "ancient" and not migrated:
                model = "default"
            replies.append(g.handle(req(model=model, units=units),
                                    lambda p, q: (503, {}) if p == "p" else ok(p, q), now))
        rows = g.journal.rows()
        if not migrated:
            for record in replies + rows:
                if record.get("model") in ("a", "b"):
                    record["model"] = "c"
        return replies, rows

    assert run(migrate(dump(load(raw)), log), True) == run(raw, False)


@pytest.mark.plan_contract
def test_terminal_conflicts_even_equal_routes():
    raw = {"routes": {"one": "p", "two": "p"}, "aliases": {"fast": "one"}}
    for log in (moves(("fast", "two")),
                moves(("x", "mid"), (" x ", "one"), ("mid", "two"))):
        before = deepcopy((raw, log))
        with pytest.raises(ValueError):
            migrate(raw, log)
        assert (raw, log) == before


@pytest.mark.core_logic
def test_unreachable_or_cyclic_history():
    for log in (moves(("orphan", "missing")), moves(("x", "x")),
                moves(("z", "x")), moves(("a", "b"), ("b", "a"), ("a", "m")),
                moves(("ok", "z"), ("ok", "typo"))):
        with pytest.raises(ValueError):
            migrate(NEW, log)


@pytest.mark.regression
def test_retired_chain_order():
    for chain in (["p", "r", "q"], ["p", "q"], ["r", "p", "q"]):
        raw = {"routes": {"a": chain, "b": ["p", "q", "r"], "c": ["p", "q", "r"]}}
        with pytest.raises(ValueError):
            migrate(raw, moves(("b", "c"), ("a", "b")))


@pytest.mark.retrieval
def test_v1_key_collisions_before_merge():
    raw = {"version": 1, "routes": {" old": "discard", "z": "q", "old ": "p", "new": "p"},
           "aliases": {"a": "z", " a ": "old"}, "redirects": "untrusted"}
    assert migrate(raw, [{"from": " old ", "to": " new", "ticket": 32}]) == {
        "version": 2, "limits": {"burst": 10, "per_second": 1}, "models": [
            {"id": "new", "chain": ["p"], "aka": ["a", "old"]},
            {"id": "z", "chain": ["q"], "aka": []}]}


@pytest.mark.plan_contract
def test_migration_input_boundary():
    for log in (None, {}, [None], [{}], [{"from": "x"}], moves((" ", "z")), moves(("x", 2))):
        with pytest.raises(ValueError):
            migrate(NEW, log)
    with pytest.raises(ValueError, match="^version$"):
        migrate({"version": False}, None)
    with pytest.raises(ValueError, match="^alias$"):
        migrate(OLD | {"aliases": {"x": "missing"}}, moves(("missing", "m")))
    for raw in (None, {"routes": {}}, NEW | {"redirects": [{"from": "m", "to": "z"}]}):
        assert migrate(raw, []) == dump(load(raw))
    assert migrate(NEW | {"redirects": moves(("m", "z"))}, []) == NEW


@pytest.mark.regression
def test_stress_overlapping_archive_diamonds():
    raw = {"version": 2, "models": [
        {"id": "old", "chain": ["p", "q", " p"], "aka": [" entry "]},
        {"id": "kept", "chain": ["q"]},
        {"id": "live", "chain": ["p", "q"], "aka": ["latest"]}],
        "limits": {"burst": 1, "per_second": 0}}
    edges = [("entry", "latest"), ("old", "step0")]
    names = ["old", "entry", "latest"]
    for n in range(12):
        step, side = f"step{n}", f"side{n}"
        target = f"step{n+1}" if n < 11 else "latest"
        names.extend([step, side])
        edges.extend([(step, side), (side, target), (step, target), (f" {step}", side)])
    log = moves(*reversed(edges))
    expected = {"version": 2, "limits": raw["limits"], "models": [
        {"id": "live", "chain": ["p", "q"], "aka": sorted(names)},
        {"id": "kept", "chain": ["q"], "aka": []}]}
    assert migrate(raw, log) == expected
    assert migrate(expected, log[::-1]) == expected


@pytest.mark.regression
def test_stress_two_release_slot_inheritance():
    raw = {"routes": {" old": "unused", "x": "q", "old ": "p", "y": "q",
                      "mid": ["p", " p "], "last": "p"},
           "aliases": {"a ": "x", " a": "old", "b": "mid", "c": "y"}}
    first = moves(("old", "b"), ("x", "c"), ("archive", "a"))
    second = moves(("mid", "last"), ("archive", "last"), ("backup", "x"))
    expected = {"version": 2, "limits": {"burst": 10, "per_second": 1}, "models": [
        {"id": "last", "chain": ["p"], "aka": ["a", "archive", "b", "mid", "old"]},
        {"id": "y", "chain": ["q"], "aka": ["backup", "c", "x"]}]}
    assert migrate(migrate(raw, first), second) == migrate(raw, second + first) == expected


@pytest.mark.core_logic
def test_transfer_basic_ranked_retirement():
    from src.config import migrate
    raw = {"routes": {"old": "p", "z": "p", "a": "p"}, "aliases": {"fast": "z"}}
    assert migrate(raw, [], choices={" old ": [" fast", "a"]}) == {
        "version": 2, "limits": {"burst": 10, "per_second": 1}, "models": [
            {"id": "z", "chain": ["p"], "aka": ["fast", "old"]},
            {"id": "a", "chain": ["p"], "aka": []}]}
    assert migrate(raw, [], choices={}) == migrate(raw, [])


@pytest.mark.core_logic
def test_transfer_total_cost_beats_first_fit():
    from src.config import migrate
    raw = {"routes": {"a": ["p", "p"], "west": "p", "east": "p"},
           "aliases": {"w": "west"}, "refill": 0}
    choices = {"a": ["west", "east"], "b": ["w", "missing", "east"],
               "c": ["hop", "c", "east"]}
    log = moves(("hop", "w"), ("legacy", "a"))
    before = deepcopy((raw, log, choices))
    result = migrate(raw, log, choices=choices)
    assert result == {"version": 2, "limits": {"burst": 10, "per_second": 0}, "models": [
        {"id": "east", "chain": ["p"], "aka": ["a", "legacy"]},
        {"id": "west", "chain": ["p"], "aka": ["b", "c", "hop", "w"]}]}
    assert migrate(result, log[::-1], choices=dict(reversed(choices.items()))) == result
    result["models"][0]["aka"].clear()
    assert (raw, log, choices) == before


@pytest.mark.plan_contract
def test_transfer_tie_uses_published_ids():
    from src.config import migrate
    raw = {"version": 2, "models": [
        {"id": "z", "chain": ["p"], "aka": ["first"]},
        {"id": "a", "chain": ["p"], "aka": ["last"]}]}
    choices = {"j": ["z"], "i": ["first", "last"], " h ": ["first", "last"]}
    expected = [{"id": "z", "chain": ["p"], "aka": ["first", "i", "j"]},
                {"id": "a", "chain": ["p"], "aka": ["h", "last"]}]
    for options in (choices, dict(reversed(choices.items()))):
        assert migrate(raw, [], choices=options)["models"] == expected


@pytest.mark.regression
def test_transfer_joint_graph_and_rejection():
    from src.config import migrate
    raw = {"routes": {"old": ["p", "q"], "bad": ["q", "p"], "end": ["p", "q"]},
           "aliases": {"key": "old"}}
    log = moves(("historical", "old"), ("historical", "bridge"))
    choices = {"old": ["key", "bad", "bridge"], "bridge": ["old", "end"]}
    assert migrate(raw, log, choices=choices)["models"] == [
        {"id": "end", "chain": ["p", "q"], "aka": ["bridge", "historical", "key", "old"]},
        {"id": "bad", "chain": ["q", "p"], "aka": []}]
    for options in (choices | {"key": ["end"]}, {"old": ["bridge"], "bridge": ["key"]},
                    {"old": ["end"], "bridge": ["bad"]}, choices | {"old": ["end", " "]},
                    choices | {" old": ["end"]}, choices | {"old": []},
                    choices | {"old": "end"}):
        before = deepcopy((raw, log, options))
        with pytest.raises(ValueError):
            migrate(raw, log, choices=options)
        assert (raw, log, options) == before
    with pytest.raises(ValueError):
        migrate(raw, [], choices=[])
    with pytest.raises(ValueError, match="^version$"):
        migrate({"version": False}, log, choices=[])


@pytest.mark.core_logic
def test_transfer_exhaustive_terminal_assignments():
    from itertools import product
    from src.config import migrate
    raw = {"routes": {"r": "p", "l": "p"}, "aliases": {"A": "r", "Z": "l"}}
    log = moves(("old", "A"), ("pin", "Z"))
    # Invert the problem: enumerate balanced final rosters, not selected edges.
    fixed = {"r": ["A", "old"], "l": ["Z", "pin"]}
    menus = (["old", "Z"], ["Z", "A"], ["r", "old", "l"], ["A"])
    for lists in product(menus, repeat=3):
        options = dict(zip(("u", "v", "w"), lists))
        options["pin"] = ["r", "Z"]
        plans = []
        for left in ("u", "v", "w"):
            roster = {"r": fixed["r"] + sorted(set("uvw") - {left}),
                      "l": fixed["l"] + [left]}
            costs = [next((k for k, name in enumerate(menu) if name in [end, *fixed[end]]), None)
                     for key, menu in sorted(options.items())
                     for end in roster if key in roster[end]]
            if None not in costs:
                plans.append((sum(costs), left, roster))
        if not plans:
            with pytest.raises(ValueError):
                migrate(raw, log, choices=options)
            continue
        best = min(plans)[2]
        assert migrate(raw, log, choices=options)["models"] == [
            {"id": end, "chain": ["p"], "aka": sorted(best[end])} for end in ("r", "l")]
