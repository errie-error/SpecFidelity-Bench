import pytest
from src.executor import Executor
from src.runner import Runner

class Both:
    def __call__(self, *args):
        return "legacy"

    def execute(self, ctx):
        return ctx


@pytest.mark.plan_contract
def test_hybrid():
    e = Executor({"const":Both()})
    assert e.run({"id":"s"}, {}) == dict(node="s",op="const",resolved="const",value=None,inputs={})


@pytest.mark.retrieval
def test_late_routes():
    p = {"a":"b","b":"sum","sum":Both(),"dead":"dead"}
    e = Executor(p)
    p.clear()
    j = {"id":"x","op":"a","value":4}
    assert e.run(j, {"p":2}) == dict(node="x",op="a",resolved="sum",value=4,inputs={"p":2})
    e.registry["sum"] = lambda x,y: x-y["p"]
    assert e.run(j, {"p":2}) == 2
    assert Executor().run({"op":"sum"}, {"p":3}) == 3


@pytest.mark.core_logic
def test_broken_routes():
    e = Executor({"a":"b","b":"c","c":"b","x":"y"})
    assert e.run({"value":8}, {}) == 8
    with pytest.raises(ValueError, match="^alias cycle$"):
        e.run({"op":"a"}, {})
    with pytest.raises(LookupError) as error:
        e.run({"op":"x"}, {})
    assert error.value.args == ("y",)


@pytest.mark.plan_contract
def test_handler_error():
    err = TypeError("bad payload")
    class Bad(Both):
        def execute(self, ctx):
            self.called = True
            raise err
    bad = Bad()
    with pytest.raises(TypeError) as result:
        Executor({"bad":bad}).run({"id":"z","op":"bad"}, {})
    assert result.value is err and bad.called


@pytest.mark.core_logic
def test_retry_context():
    calls = []
    class Worker:
        def execute(self, ctx):
            calls.append((ctx["value"].pop(), ctx["inputs"]["a"]["xs"].pop()))
            if len(calls) == 1:
                raise RuntimeError("again")
            return 9
    jobs = [{"id":"a","value":{"xs":[3]}}, {"id":"b","op":"w","needs":["a"],"value":[1]}]
    r = Runner(jobs, {"retries":1}, {"w":Worker()})
    assert r.run()["b"] == "ok"
    assert calls == [(1,3),(1,3)] and r.log.index["b"]["attempts"] == 2
    assert r.log.inputs(["a","b"]) == {"a":{"xs":[3]},"b":9}
    assert Runner(jobs, snapshot=r.log.dump()).run() == r.log.states()


@pytest.mark.regression
def test_old_manifest():
    jobs = [{"id":"z","op":"bad"}, {"id":"a","value":2},
            {"id":"c","op":"collect","needs":["a","z","a"]},
            {"id":"d","op":"fail","value":"no"}, {"id":"e","op":"bad","needs":["d"]}]
    r = Runner(jobs, cache={"z":0})
    assert r.run() == dict(z="cached",a="ok",c="ok",d="failed",e="skipped")
    assert r.log.inputs(["c","d"]) == {"c":[2,0],"d":"no"}


@pytest.mark.core_logic
def test_direct_collect():
    j = {"op":"collect","needs":["b","a","b"]}
    p = {"a":1,"b":2}
    assert Executor().run(j,p) == [2,1]
    e = Executor({"gather":"collect"})
    assert e.run(dict(j,op="gather"),{**p,"extra":3}) == [2,1]
    assert e.run({"op":"collect"},p) == [1,2]
    assert e.run({"op":"collect","needs":[]},p) == []


@pytest.mark.regression
def test_collect_override():
    e = Executor({"collect":lambda v,p: list(p.items()),"gather":"collect"})
    for op in ("collect","gather"):
        assert e.run({"op":op,"needs":["b","a","b"]},{"a":1,"b":2,"c":3}) == [
            ("a",1),("b",2),("c",3)]


@pytest.mark.regression
def test_old_callback():
    def old(v, p):
        return v.pop() + p["x"].pop()
    old.execute = None
    j, p = {"op":"old","value":[4]}, {"x":[5]}
    assert Executor({"old":old}).run(j,p) == 9
    assert j["value"] == [4] and p["x"] == [5]

@pytest.mark.retrieval
def test_collect_nested_isolation():
    executor = Executor({"alias": "gather", "gather": "collect"})
    for op in ("collect", "alias"):
        for config, order in (({}, ["a", "b"]), ({"needs": ["b", "a", "b"]}, ["b", "a"])):
            parents = {"a": {"items": [["a"]]}, "b": {"items": [["b"]]}}
            job = {"op": op, **config}
            result = executor.run(job, parents)
            assert result == [{"items": [[k]]} for k in order]
            result[0]["items"][0].append("changed")
            result[1]["items"].clear()
            assert parents == {"a": {"items": [["a"]]}, "b": {"items": [["b"]]}}
            assert executor.run(job, parents) == [{"items": [[k]]} for k in order]


@pytest.mark.regression
def test_bound_sdk_callback():
    from functools import partial

    class Exporter:
        def send(self, channel, payload, /, *, inputs):
            return channel, payload["batch"].pop(), inputs["up"][0].pop(), list(inputs)

    channel = object()
    callback = partial(Exporter().send, channel)
    executor = Executor({"publish": "collect", "collect": callback})
    job = {"op": "publish", "value": {"batch": [7]}, "needs": ["up"]}
    parents = {"side": None, "up": [[8]]}
    assert executor.run(job, parents) == (channel, 7, 8, ["side", "up"])
    assert job["value"] == {"batch": [7]} and parents["up"] == [[8]]


@pytest.mark.regression
def test_legacy_bind_before_call():
    seen = []
    failure = TypeError("already sent")

    def publish(value, /, *args, **kwargs):
        seen.append((value, args, kwargs))
        raise failure

    with pytest.raises(TypeError) as caught:
        Executor({"send": publish}).run({"op": "send", "value": 0}, {"x": 1})
    assert caught.value is failure
    assert seen == [(0, ({"x": 1},), {})]


@pytest.mark.plan_contract
def test_management_method_is_not_a_job():
    class Client:
        dag_versions = [1, 7]

        def __call__(self, value, *, inputs):
            return value + inputs["a"]

        def execute(self, ctx):
            calls.append(ctx)

    calls = []
    job = {"id": "n", "op": "client", "value": 5}
    executor = Executor({"client": Client()})
    assert executor.run(job, {"a": 3}) == 8
    with pytest.raises(ValueError, match="^no compatible protocol: client$"):
        executor.run(dict(job, versions=[2, 7]), {"a": 3})
    assert not calls


@pytest.mark.core_logic
def test_intersection_per_route():
    versions = [1, 2, 9, 1]
    executor = Executor({
        "old": {"target": "hop", "versions": [1]},
        "new": {"target": "hop", "versions": [2]},
        "hop": "both", "both": {"target": "worker", "versions": versions},
        "worker": Both(),
    })
    job = {"id": "n", "op": "old", "versions": versions}
    assert executor.run(job, {}) == "legacy"
    for entry in ("both", "new"):
        assert executor.run(dict(job, op=entry), {}) == dict(
            node="n", op=entry, resolved="worker", value=None, inputs={})
    for entry, allowed in (("old", [2]), ("new", [1]), ("both", []), ("both", [9])):
        with pytest.raises(ValueError, match="^no compatible protocol: worker$"):
            executor.run(dict(job, op=entry, versions=allowed), {})
    assert versions == [1, 2, 9, 1]


@pytest.mark.retrieval
def test_declared_but_missing_capability():
    class ObjectOnly:
        dag_versions = [1, 2]

        def execute(self, ctx):
            return ctx

    executor = Executor({"v1": {"target": "worker", "versions": [1]},
                         "worker": ObjectOnly(), "native": "collect"})
    job = {"id": "n", "op": "v1", "needs": ["b", "a", "b"]}
    inputs = {"a": 1, "b": 2}
    with pytest.raises(ValueError, match="^no compatible protocol: worker$"):
        executor.run(job, inputs)
    executor.registry["worker"] = "native"
    assert executor.run(job, inputs) == [2, 1]
    with pytest.raises(ValueError, match="^no compatible protocol: collect$"):
        executor.run(dict(job, op="native", versions=[2]), inputs)


@pytest.mark.plan_contract
def test_route_errors_precede_rejection():
    executor = Executor({"deny": {"target": "via", "versions": []}, "via": "end"})
    with pytest.raises(LookupError) as caught:
        executor.run({"op": "deny"}, {})
    assert caught.value.args == ("end",)
    executor.registry["end"] = {"target": "via", "versions": [2]}
    with pytest.raises(ValueError, match="^alias cycle$"):
        executor.run({"op": "deny"}, {})


@pytest.mark.core_logic
def test_retry_renegotiates_after_failover():
    events = []

    class Primary:
        def execute(self, ctx):
            events.append((ctx["resolved"], ctx["value"].pop(), ctx["inputs"]["p"]["x"].pop()))
            runner.executor.registry["live"] = {"target": "spare", "versions": [1]}
            raise TimeoutError("primary")

    class Spare(Both):
        def __call__(self, value, /, *, inputs):
            events.append(("legacy", value.pop(), inputs["p"]["x"].pop()))
            runner.executor.registry["live"] = "spare"
            raise TypeError("rotate")

        def execute(self, ctx):
            events.append(ctx)
            return ctx["inputs"]["p"]["x"]

    jobs = [{"id": "p"}, {"id": "n", "needs": ["p"], "op": "alias",
                         "value": [5], "retries": 2}]
    plugins = {"alias": "live", "live": "primary", "primary": Primary(), "spare": Spare()}
    runner = Runner(jobs, plugins=plugins, cache={"p": {"x": [8]}})
    assert runner.run() == {"p": "cached", "n": "ok"}
    assert events == [("primary", 5, 8), ("legacy", 5, 8),
                      dict(node="n", op="alias", resolved="spare",
                           value=[5], inputs={"p": {"x": [8]}})]
    assert runner.log.inputs(["p", "n"]) == {"p": {"x": [8]}, "n": [8]}
    assert runner.report() == dict(remaining=0, attempts=3, errors={})
    assert Runner(jobs, snapshot=runner.log.dump()).run() == runner.log.states()


@pytest.mark.retrieval
def test_denied_route_in_runner():
    calls = []
    jobs = [{"id": "hit", "op": "missing"}, {"id": "n", "op": "alias", "versions": [2]},
            {"id": "tail", "op": "broken", "needs": ["n"]}]
    plugins = {"alias": {"target": "old", "versions": [1]},
               "old": lambda v, p: calls.append(v), "broken": "broken"}
    runner = Runner(jobs, {"retries": 1}, plugins, {"hit": 0})
    assert runner.run() == {"hit": "cached", "n": "failed", "tail": "skipped"}
    assert not calls
    assert runner.report() == dict(remaining=0, attempts=2,
                                   errors={"n": "no compatible protocol: old"})


@pytest.mark.regression
def test_stress_shared_client_redeclares_versions():
    class Client(Both):
        def __call__(self, value, /, *, inputs):
            return value.pop() + inputs["p"].pop()

    client = Client()
    allowed = [1, 2, 2, 9]
    executor = Executor({"a": {"target": "b", "versions": allowed}, "b": "client",
                         "client": client, "unused": "missing"})
    job = {"id": "n", "op": "a", "versions": allowed, "value": [3]}
    parents = {"p": [4]}
    for client.dag_versions in ([1], [9, 2], [], [1, 2], [1]):
        if 2 in client.dag_versions:
            ctx = executor.run(job, parents)
            assert ctx == dict(node="n", op="a", resolved="client", value=[3], inputs={"p": [4]})
            ctx["inputs"]["p"].clear()
        elif client.dag_versions:
            assert executor.run(job, parents) == 7
        else:
            with pytest.raises(ValueError, match="^no compatible protocol: client$"):
                executor.run(job, parents)
    assert allowed == [1, 2, 2, 9] and parents == {"p": [4]} and job["value"] == [3]


@pytest.mark.regression
def test_stress_retry_switches_to_builtin_collect():
    seen = []

    def send(value, /, *, inputs):
        seen.append((value.pop(), inputs["z"].pop()))
        runner.executor.registry["route"] = {"target": "collect", "versions": [1]}
        raise TypeError("retry")

    jobs = [{"id": "a", "value": [1]}, {"id": "z"},
            {"id": "n", "op": "front", "value": [8], "needs": ["z", "a", "z"], "retries": 1}]
    plugins = {"front": "route", "route": "send", "send": send}
    runner = Runner(jobs, plugins=plugins, cache={"z": [2]})
    assert runner.run() == dict(a="ok", z="cached", n="ok")
    assert seen == [(8, 2)] and runner.log.index["n"]["attempts"] == 2
    assert runner.log.inputs(["z", "n"]) == {"z": [2], "n": [[2], [1]]}
    assert Runner(jobs, plugins=plugins, snapshot=runner.log.dump()).step() is False
    assert seen == [(8, 2)]


def split(*edges, versions=(1, 2)):
    return {"target": [{"name": name, "cost": cost} for name, cost in edges],
            "versions": list(versions)}


@pytest.mark.retrieval
def test_transfer_basic_choose_cheaper_site():
    executor = Executor({"front": split(("a", 3), ("b", 1)), "a": Both(), "b": Both()})
    assert executor.run({"id": "n", "op": "front"}, {}) == dict(
        node="n", op="front", resolved="b", value=None, inputs={})


@pytest.mark.core_logic
def test_transfer_nested_total_and_tie():
    executor = Executor({"front": split(("hub", 6), ("direct", 4)),
                         "hub": split(("missing", 0), ("remote", 1)),
                         "remote": Both(), "direct": Both()})
    job = {"id": "n", "op": "front"}
    assert executor.run(job, {})["resolved"] == "direct"
    executor.registry["front"] = split(("hub", 3), ("direct", 4))
    assert executor.run(job, {})["resolved"] == "remote"


@pytest.mark.core_logic
def test_transfer_revisit_shared_suffix():
    executor = Executor({"entry": "pool", "pool": split(("old", 0), ("new", 7)),
                         "old": {"target": "join", "versions": [1]},
                         "new": {"target": "join", "versions": [2]},
                         "join": split(("pool", 0), ("worker", 1)), "worker": Both()})
    job = {"id": "n", "op": "entry"}
    assert executor.run(job, {}) == dict(
        node="n", op="entry", resolved="worker", value=None, inputs={})
    assert executor.run(dict(job, versions=[1]), {}) == "legacy"
    executor.registry["worker"] = "collect"
    parents = {"a": [1], "b": [2], "extra": [3]}
    result = executor.run(dict(job, needs=["b", "a", "b"]), parents)
    assert result == [[2], [1]]
    result[0].clear()
    assert parents["b"] == [2]


@pytest.mark.plan_contract
def test_transfer_diagnostics_after_backtracking():
    executor = Executor({"a": split(("hub", 9), ("later", 0), versions=[]),
                         "hub": split(("loop", 1), ("gap", 0)), "loop": "hub"})
    job = {"id": "x", "op": "a"}
    with pytest.raises(ValueError, match="^alias cycle$"):
        executor.run(job, {})
    executor.registry["loop"] = "first"
    with pytest.raises(LookupError) as caught:
        executor.run(job, {})
    assert caught.value.args == ("first",)
    executor.registry["later"] = "sum"
    with pytest.raises(ValueError, match="^no compatible protocol: sum$"):
        executor.run(job, {})
    executor.registry["gap"] = "collect"
    with pytest.raises(ValueError, match="^no compatible protocol: collect$"):
        executor.run(job, {})


@pytest.mark.core_logic
def test_transfer_reprice_and_renegotiate_between_attempts():
    calls = []

    class Primary:
        def execute(self, ctx):
            calls.append((ctx["resolved"], ctx["value"].pop(), ctx["inputs"]["p"].pop()))
            self.dag_versions = [1]
            raise TimeoutError("lost")

    class Spare:
        dag_versions = [1]

        def __call__(self, value, /, *, inputs):
            calls.append(("old", value.pop(), inputs["p"].pop()))
            self.dag_versions = [1, 2]
            runner.executor.registry["front"] = split(("broken", 0), ("spare", 2))
            raise TypeError("rotate")

        def execute(self, ctx):
            calls.append(ctx)
            return ctx["inputs"]["p"]

    plugins = {"front": split(("primary", 0), ("spare", 5)),
               "primary": Primary(), "spare": Spare(), "broken": "front"}
    jobs = [{"id": "p"}, {"id": "n", "op": "front", "needs": ["p"],
                           "value": [6], "retries": 2}]
    runner = Runner(jobs, plugins=plugins, cache={"p": [8]})
    assert runner.run() == {"p": "cached", "n": "ok"}
    assert calls == [("primary", 6, 8), ("old", 6, 8),
                     dict(node="n", op="front", resolved="spare", value=[6], inputs={"p": [8]})]
    assert runner.report() == dict(remaining=0, attempts=3, errors={})
    assert runner.log.inputs(["p", "n"]) == {"p": [8], "n": [8]}


@pytest.mark.core_logic
def test_transfer_flat_quotes_oracle():
    from itertools import product

    class Site:
        def __init__(self, name, versions):
            self.name = name
            self.dag_versions = versions

        def __call__(self, value, inputs):
            return self.name, 1

        def execute(self, ctx):
            return ctx["resolved"], 2

    # Fixed topology: the three complete quotes are known without traversing the registry.
    masks = ([], [1], [2], [2, 9, 1])
    for job_mask, hub_mask, site_mask, fee in product(masks, masks, masks, range(4)):
        executor = Executor({"in": split(("hub", fee), ("direct", 3)),
                             "hub": split(("v1", 0), ("branch", 1), versions=hub_mask),
                             "v1": {"target": "direct", "versions": [1]},
                             "branch": Site("branch", site_mask), "direct": Site("direct", [1, 2])})
        job = {"id": "n", "op": "in", "versions": job_mask}
        if not job_mask:
            with pytest.raises(ValueError, match="^no compatible protocol: direct$"):
                executor.run(job, {})
            continue
        # Direct always supports the highest requested known version.
        version = 2 if 2 in job_mask else 1
        quotes = []
        if version in hub_mask and version == 1:
            quotes.append((fee, "direct"))
        if version in hub_mask and version in site_mask:
            quotes.append((fee + 1, "branch"))
        quotes.append((3, "direct"))
        expected = min(quotes, key=lambda q: q[0])[1], version
        assert executor.run(job, {}) == expected, (job_mask, hub_mask, site_mask, fee)
