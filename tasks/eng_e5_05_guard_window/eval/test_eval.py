import pytest

from src.engine import Studio
from src.model import Choice, Job, Rule
from src.policy import Policy

import json

from src.budget import Budget
from src.journal import Journal
from src.replay import replay
from src.settings import configure

cards = ["r|red|ink|Y", "b|blue|ink|Y", "n|red|cut|N"]
cfg = {"window": 5, "rates": {"ink": 2}, "limit": 3, "limits": {"red": 4}}
yes = Choice(True, "listed", "r")


@pytest.mark.plan_contract
def test_config():
    rates = {"a": 0}
    s = configure({"window": 2, "rates": rates})
    rates.clear()
    assert (s.span, s.rates) == (2, {"a": 0})
    assert configure({"rates": False}).rates is None
    for win, raw, code in [(True, [], "window"), (0, {}, "window"), (2, [], "rates"),
                           (2, {"a": False}, "rates"), (2, {"a": -1}, "rates")]:
        with pytest.raises(ValueError, match=f"^{code}$"):
            configure({"window": win, "rates": raw})


@pytest.mark.core_logic
def test_ledger():
    b = Budget(configure(cfg))
    for tick in (4, 0):
        assert b.admit(Job("x", "red", "ink", tick=tick), yes) == yes
    assert b.usage() == {"red": 4}
    assert b.admit(Job("y", "red", "ink"), yes) == Choice(False, "limit", "r")
    assert b.admit(Job("z", "red", "ink", tick=10), yes) == yes
    assert b.reset("red") == 2
    assert b.admit(Job("q", "red", "ink"), yes) == yes


@pytest.mark.core_logic
def test_multi_unit_charge():
    s = Studio(cards, cfg)
    row = s.submit(Job("two", "red", "ink", units=2))
    assert row["allowed"] is True
    assert row["meter"] == {"period": 0, "charged": 4, "left": 0}
    assert s.budget.usage() == {"red": 4}


@pytest.mark.retrieval
def test_advance_denied():
    s = Studio(cards, cfg)
    s.submit(Job("a", "red", "ink"))
    refusal = s.submit(Job("b", "red", "cut", tick=5))
    assert refusal["reason"] == "listed" and not refusal["allowed"]
    assert s.budget.usage() == {}
    s.submit(Job("c", "red", "ink", tick=7))
    late = s.submit(Job("d", "red", "cut", tick=4))
    assert (late["reason"], late["key"]) == ("late", "n")
    assert late["meter"] == {"period": 0, "charged": 0, "left": 2}


@pytest.mark.plan_contract
def test_retry():
    s = Studio(cards, cfg)
    bad = s.submit(Job("a", "blue", "ink", units=2))
    assert (bad["reason"], bad["key"]) == ("limit", "b")
    bad["meter"].clear()
    again = s.submit(Job("a", "blue", "preview", tick=99))
    assert again["meter"] == {"period": 0, "charged": 0, "left": 3}
    first = s.submit(Job("b", "blue", "ink"))
    assert first["allowed"] and first["meter"]["left"] == 1
    s.policy.reload([])
    assert s.submit(Job("b", "blue", "cut")) == first
    assert s.report("blue") == {"requests": 2, "reasons": {"limit": 1, "listed": 1}, "remaining": 1}


@pytest.mark.retrieval
def test_free_preview():
    s = Studio([], {"window": 1, "limit": 0, "rates": {"preview": 0}})
    r = s.submit(Job("1", "blue", "preview", units=8))
    assert r["allowed"] and r["meter"] == {"period": 0, "charged": 0, "left": 0}
    assert s.budget.usage() == {}
    assert Studio([], {"window": 1}).submit(Job("1", "a", "preview"))["meter"]["charged"] == 1


@pytest.mark.core_logic
def test_replay():
    batch = [dict(ticket=t, team=g, tool="ink", tick=k)
             for t, g, k in [("x", "blue", 10), ("x", "red", 0), ("y", "blue", 11),
                             ("z", "red", 5), ("x", "red", 8)]]
    result = replay(batch, cards, cfg)
    assert [r["meter"]["left"] for r in result["events"]] == [1, 2, 1, 2, 2]
    assert result["events"][1] == result["events"][-1]
    assert result["reports"] == {
        "red": {"requests": 2, "reasons": {"listed": 2}, "remaining": 2},
        "blue": {"requests": 2, "reasons": {"listed": 1, "limit": 1}, "remaining": 1}}


@pytest.mark.plan_contract
def test_journal():
    log = Journal()
    meter = {"period": 2, "charged": 2, "left": 1}
    expected = dict(ticket="一", team="red", tool="ink", allowed=True, key="r",
                    reason="listed", notes={}, meter=meter.copy())
    row = log.record(Job("一", "red", "ink"), yes, meter=meter)
    assert row == expected
    meter.clear()
    row["meter"].clear()
    log.rows()[0]["meter"].clear()
    assert log.lines() == json.dumps(expected, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


@pytest.mark.regression
def test_lifetime():
    s = Studio([], {"limit": 1, "rates": {"preview": 0}})
    rows = s.run([Job("x", "a", "preview", tick=t) for t in [0, 999]])
    assert [row["reason"] for row in rows] == ["sample", "limit"]
    assert all("meter" not in row for row in rows)
    assert s.report("a")["requests"] == 2

@pytest.mark.core_logic
def test_late_allowed_does_not_charge():
    studio = Studio(cards, cfg)
    studio.submit(Job("current", "red", "ink", tick=5))
    late = studio.submit(Job("older", "red", "ink", tick=4))
    assert (late["allowed"], late["reason"], late["key"]) == (False, "late", "r")
    assert late["meter"] == {"period": 0, "charged": 0, "left": 2}
    assert studio.budget.usage() == {"red": 2}
    assert studio.submit(Job("still_old", "red", "ink", tick=4))["reason"] == "late"
    current = studio.submit(Job("next", "red", "ink", tick=6))
    assert current["meter"] == {"period": 1, "charged": 2, "left": 0}


refund_cfg = dict(cfg, reversal_tool=" 退 ", rates={"ink": 2, "退": 9, "free": 0})


def refund(ticket, source, tick=0, units=1, team="red"):
    return Job(ticket, team, "退", units=units, tick=tick, notes={"of": source})


@pytest.mark.plan_contract
def test_reversal_configuration_and_route():
    assert configure(refund_cfg).reversal_tool == "退"
    assert configure({"reversal_tool": []}).reversal_tool is None
    assert configure(cfg).reversal_tool is None
    for tool in ["  ", None, True, []]:
        with pytest.raises(ValueError, match="^reversal_tool$"):
            configure(dict(cfg, reversal_tool=tool))
    with pytest.raises(ValueError, match="^rates$"):
        configure(dict(cfg, rates={"ink": False}, reversal_tool=None))
    for config in [cfg, {"reversal_tool": "退"}]:
        studio = Studio(["t|red|退|Y"], config)
        assert studio.submit(refund("a", "missing"))["reason"] == "listed"
        assert "settlements" not in studio.report("red")
    studio = Studio(["t|red|退|Y"], refund_cfg)
    assert studio.submit(refund("a", "missing"))["reason"] == "unavailable"
    assert studio.submit(Job("b", "red", " 退 "))["reason"] == "unlisted"
    assert studio.report("red")["settlements"] == []


@pytest.mark.core_logic
def test_partial_reversal_after_policy_change():
    s = Studio(cards, refund_cfg)
    first = s.submit(Job("a", "red", "ink", units=2, tick=4, notes={"of": "ghost"}))
    s.policy.reload(["stop|red|退|N"])
    part = s.submit(refund("b", "a"))
    assert part == dict(ticket="b", team="red", tool="退", notes={"of": "a"},
                        key="r", allowed=True, reason="reversed",
                        meter={"period": 0, "charged": -2, "left": 2})
    too_much = s.submit(refund("c", "a", units=2))
    assert (too_much["allowed"], too_much["reason"], too_much["key"]) == (False, "excess", "r")
    assert too_much["meter"] == {"period": 0, "charged": 0, "left": 2}
    assert s.budget.usage() == {"red": 2}
    assert s.submit(refund("d", "a"))["meter"] == {"period": 0, "charged": -2, "left": 4}
    assert s.budget.usage() == {}
    assert s.submit(refund("e", "a"))["reason"] == "unavailable"
    assert s.submit(refund("a", "b", tick=50)) == first
    assert s.report("red")["settlements"] == [
        {"period": 0, "gross": 4, "refunded": 4, "net": 0, "credit_in": 0}]


@pytest.mark.core_logic
def test_budget_cross_period_credit_expires():
    b = Budget(configure(refund_cfg))
    assert b.admit(Job("a", "red", "ink", units=2), yes) == yes
    assert b.reverse(refund("b", "a")) == (Choice(True, "reversed", "r"), 2)
    assert b.reverse(refund("c", "a", tick=5, units=2)) == (Choice(False, "excess", "r"), 0)
    assert (b.usage(), b.remaining("red")) == ({}, 4)
    assert b.reverse(refund("d", "a", tick=6)) == (Choice(True, "reversed", "r"), 2)
    assert (b.usage(), b.remaining("red")) == ({}, 6)
    assert b.admit(Job("e", "red", "ink", units=3, tick=5), yes) == yes
    assert (b.usage(), b.remaining("red")) == ({"red": 6}, 0)
    assert b.reverse(refund("f", "e", tick=9, units=2)) == (Choice(True, "reversed", "r"), 4)
    assert (b.usage(), b.remaining("red")) == ({"red": 2}, 4)
    assert b.admit(Job("g", "red", "ink", units=3, tick=10), yes) == Choice(False, "limit", "r")
    assert (b.usage(), b.remaining("red")) == ({}, 4)


@pytest.mark.retrieval
def test_invalid_reversal_advances_and_late_wins():
    s = Studio(cards, refund_cfg)
    s.submit(Job("a", "red", "ink"))
    bad = s.submit(refund("b", ["a"], tick=5))
    assert bad["reason"] == "unavailable"
    assert bad["meter"] == {"period": 1, "charged": 0, "left": 4}
    s.submit(Job("c", "red", "ink", tick=8))
    for ticket, source in [("d", "a"), ("e", "missing")]:
        late = s.submit(refund(ticket, source, tick=4))
        assert (late["allowed"], late["reason"], late["key"]) == (False, "late", None)
        assert late["meter"] == {"period": 0, "charged": 0, "left": 2}
    assert s.submit(refund("f", "a", tick=6))["meter"] == {"period": 1, "charged": -2, "left": 4}
    skipped = s.submit(refund("g", "c", tick=15))
    assert skipped["reason"] == "unavailable"
    assert skipped["meter"] == {"period": 3, "charged": 0, "left": 4}
    assert s.submit(Job("h", "red", "ink", tick=10))["reason"] == "late"


@pytest.mark.core_logic
def test_only_paid_originals_are_refundable():
    s = Studio(cards + ["z|red|free|Y"], refund_cfg)
    s.run([Job("a", "red", "preview"), Job("b", "red", "free"), Job("c", "red", "cut"),
           Job("d", "red", "ink", units=2), Job("x", "blue", "ink")])
    for i, source in enumerate(["b", "c", "d", "x", " a ", None]):
        row = s.submit(refund(f"bad{i}", source))
        assert (row["allowed"], row["reason"], row["key"]) == (False, "unavailable", None)
        assert row["meter"] == {"period": 0, "charged": 0, "left": 3}
    assert s.submit(Job("none", "red", "退"))["reason"] == "unavailable"
    preview = s.submit(refund("ok", "a"))
    assert (preview["allowed"], preview["key"], preview["meter"]["charged"]) == (True, None, -1)
    assert s.submit(refund("again", "ok"))["reason"] == "unavailable"
    assert s.budget.usage() == {"blue": 2}
    assert s.submit(refund("ok", "x", team="blue"))["meter"]["left"] == 3


@pytest.mark.plan_contract
def test_reset_drops_claims_but_not_receipts():
    s = Studio(cards, refund_cfg)
    s.submit(Job("old", "red", "ink", units=2))
    s.submit(Job("blue", "blue", "ink"))
    claim = refund("credit", "old", tick=5)
    returned = s.submit(claim)
    claim.notes.clear()
    returned["meter"].clear()
    returned["notes"].clear()
    s.submit(Job("new", "red", "ink", tick=8))
    assert s.budget.reset("red") == 2
    assert s.budget.remaining("red") == 4
    cached = s.submit(Job("credit", "red", "ink", tick=500))
    assert cached["notes"] == {"of": "old"}
    assert cached["meter"] == {"period": 1, "charged": -2, "left": 6}
    for ticket, source in [("r1", "old"), ("r2", "new")]:
        assert s.submit(refund(ticket, source, tick=5))["reason"] == "unavailable"
    assert s.submit(refund("r3", "blue", team="blue"))["allowed"]
    assert s.report("red") == {
        "requests": 5, "reasons": {"listed": 2, "reversed": 1, "unavailable": 2}, "remaining": 4,
        "settlements": [{"period": 0, "gross": 4, "refunded": 2, "net": 2, "credit_in": 0},
                        {"period": 1, "gross": 2, "refunded": 0, "net": 2, "credit_in": 2}]}


@pytest.mark.core_logic
def test_journal_rebuilds_original_periods():
    log = Journal()
    log.record(Job("legacy", "red", "ink"), yes)
    log.record(Job("a", "red", "ink", units=3), yes, meter=dict(period=0, charged=6, left=0))
    log.record(Job("a", "blue", "ink", tick=20), Choice(True, "listed", "b"),
               meter=dict(period=4, charged=2, left=1))
    reverse = Choice(True, "reversed", "r")
    log.record(refund("now", "a"), reverse, meter=dict(period=0, charged=-2, left=2))
    log.record(refund("后", "a", tick=5, units=2), reverse, meter=dict(period=1, charged=-4, left=10))
    log.record(refund("none", "x", tick=10), Choice(False, "unavailable"),
               meter=dict(period=2, charged=0, left=6))
    lines = log.lines()
    expected = [{"period": 0, "gross": 6, "refunded": 6, "net": 0, "credit_in": 0},
                {"period": 1, "gross": 0, "refunded": 0, "net": 0, "credit_in": 4}]
    assert log.settlements("red") == expected
    log.settlements("red")[0].clear()
    assert log.settlements("red") == expected
    assert log.settlements("blue") == [
        {"period": 4, "gross": 2, "refunded": 0, "net": 2, "credit_in": 0}]
    assert log.lines() == lines and json.loads(lines.splitlines()[4])["meter"]["charged"] == -4


@pytest.mark.core_logic
def test_replay_reversal_changes_following_admissions():
    from dataclasses import asdict
    from src.replay import transitions

    jobs = [Job("a", "red", "ink", units=2), refund("x", "a", tick=5),
            Job("x", "red", "ink", tick=99), Job("p", "red", "preview", units=6, tick=6),
            refund("y", "p", tick=7, units=2), refund("x", "other", tick=0),
            Job("a", "blue", "ink"), refund("x", "a", tick=5, team="blue")]
    batch = [asdict(job) for job in jobs]
    before = replay(batch, cards, refund_cfg)
    after = replay(batch, cards[1:], refund_cfg)
    events = before["events"]
    assert [row["meter"]["left"] for row in events] == [0, 6, 6, 0, 2, 6, 1, 5]
    assert events[1] == events[2] == events[5]
    assert before["reports"]["red"] == {
        "requests": 4, "reasons": {"listed": 1, "reversed": 2, "sample": 1}, "remaining": 2,
        "settlements": [{"period": 0, "gross": 4, "refunded": 2, "net": 2, "credit_in": 0},
                        {"period": 1, "gross": 6, "refunded": 2, "net": 4, "credit_in": 2}]}
    assert after["reports"]["red"] == {
        "requests": 4, "reasons": {"unlisted": 1, "unavailable": 2, "limit": 1},
        "remaining": 4, "settlements": []}
    assert before["reports"]["blue"] == after["reports"]["blue"]
    assert transitions(before, after) == {
        ((True, "listed"), (False, "unlisted")): 1,
        ((True, "reversed"), (False, "unavailable")): 4,
        ((True, "sample"), (False, "limit")): 1}
    studio = Studio(cards, refund_cfg)
    assert studio.run(iter(jobs)) == events
    assert studio.journal.rows() == [events[i] for i in (0, 1, 3, 4, 6, 7)]
    assert studio.report("red") == before["reports"]["red"]
    events[1]["notes"].clear()
    assert events[5]["notes"] == {"of": "a"}


@pytest.mark.regression
def test_stress_reborrow_across_three_periods():
    s = Studio(cards, refund_cfg)
    rows = s.run([Job("a", "red", "ink", units=2), refund("x", "a", 5, 2),
                  Job("b", "red", "ink", units=4, tick=6), refund("y", "b", 10, 3),
                  Job("x", "red", "ink", tick=99), Job("c", "red", "preview", units=10, tick=12),
                  refund("z", "b", 11), refund("w", "c", 10, 10)])
    assert [row["meter"]["left"] for row in rows] == [0, 8, 0, 10, 8, 0, 2, 12]
    assert rows[4] == rows[1] and s.budget.usage() == {}
    assert s.report("red")["settlements"] == [
        dict(period=0, gross=4, refunded=4, net=0, credit_in=0),
        dict(period=1, gross=8, refunded=8, net=0, credit_in=4),
        dict(period=2, gross=10, refunded=10, net=0, credit_in=8)]


@pytest.mark.regression
def test_stress_reset_same_period_and_late_retry():
    s = Studio(cards, refund_cfg)
    s.submit(Job("a", "red", "ink", units=2, tick=6))
    s.submit(refund("partial", "a", 5))
    late = s.submit(refund("late", "a", 4))
    assert late["meter"] == dict(period=0, charged=0, left=2)
    assert s.budget.reset("red") == 2
    s.submit(Job("b", "red", "ink", units=2, tick=9))
    assert s.submit(refund("late", "b", 100)) == late
    assert s.submit(refund("gone", "a", 9))["reason"] == "unavailable"
    assert s.submit(refund("ok", "b", 10, 2))["meter"] == dict(period=2, charged=-4, left=8)
    assert s.report("red") == {
        "requests": 6, "reasons": {"listed": 2, "reversed": 2, "late": 1, "unavailable": 1},
        "remaining": 8, "settlements": [
            dict(period=1, gross=8, refunded=6, net=2, credit_in=0),
            dict(period=2, gross=0, refunded=0, net=0, credit_in=4)]}


pool_cfg = dict(refund_cfg, pool_reversals=True)


def _pool(ticket, names, ceiling, units, tick=0):
    return refund(ticket, {"pool": names, "ceiling": ceiling}, tick, units)


@pytest.mark.core_logic
def test_transfer_basic_combined_receipt():
    s = Studio(cards, pool_cfg)
    s.run([Job("a", "red", "ink"), Job("b", "red", "preview")])
    request = _pool("x", ["b", "a"], 3, 2)
    row = s.submit(request)
    assert row == dict(ticket="x", team="red", tool="退", reason="reversed", allowed=True,
                       notes=request.notes, key=None, meter=dict(period=0, charged=-3, left=4, parts=[
                           dict(ticket="b", units=1, amount=1), dict(ticket="a", units=1, amount=2)]))
    assert s.budget.usage() == {}
    assert s.report("red")["settlements"] == [
        dict(period=0, gross=3, refunded=3, net=0, credit_in=0)]


@pytest.mark.core_logic
def test_transfer_credit_tie_and_remaining_claims():
    b = Budget(configure(pool_cfg))
    for name, time, units in [("old", 4, 1), ("first", 5, 1), ("second", 6, 1)]:
        assert b.admit(Job(name, "red", "ink", tick=time, units=units), yes) == yes
    request = _pool("mix", ["second", "first", "old"], 4, 2, 7)
    assert b.reverse(request) == (Choice(True, "reversed"), 4)
    assert (b.remaining("red"), b.usage()) == (4, {"red": 2})
    # Equal total: previous-period money first, then candidate order, not sale order.
    for ticket in ("old", "second"):
        assert b.reverse(refund("retry-" + ticket, ticket, 8)) == (Choice(False, "unavailable"), 0)
    assert b.reverse(refund("last", "first", 9)) == (Choice(True, "reversed", "r"), 2)
    assert b.remaining("red") == 6 and b.usage() == {}


@pytest.mark.core_logic
def test_transfer_replay_split_audit_and_retries():
    from copy import deepcopy
    from dataclasses import asdict
    from src.replay import transitions

    jobs = [Job("a", "red", "ink", units=2), Job("b", "red", "preview", tick=5),
            _pool("x", ["b", "ghost", "a", "b"], 3, 2, 6), Job("x", "red", "ink", tick=99),
            Job("spend", "red", "preview", units=6, tick=7), refund("y", "a", 8)]
    records = [asdict(j) for j in jobs]
    untouched = deepcopy(records)
    before, after = (replay(records, policy, pool_cfg) for policy in (cards, []))
    assert records == untouched and before["jobs"] == after["jobs"] == records
    events = before["events"]
    assert events[2] == events[3]
    assert events[2]["meter"] == dict(period=1, charged=-3, left=6, parts=[
        dict(ticket="b", units=1, amount=1), dict(ticket="a", units=1, amount=2)])
    assert events[-1]["meter"] == dict(period=1, charged=-2, left=2)
    assert before["reports"]["red"] == {
        "requests": 5, "remaining": 2, "reasons": {"listed": 1, "sample": 2, "reversed": 2},
        "settlements": [dict(period=0, gross=4, refunded=4, net=0, credit_in=0),
                        dict(period=1, gross=7, refunded=1, net=6, credit_in=4)]}
    assert after["reports"]["red"]["settlements"] == [
        dict(period=1, gross=1, refunded=0, net=1, credit_in=0)]
    assert transitions(before, after) == {
        ((True, "listed"), (False, "unlisted")): 1,
        ((True, "reversed"), (False, "excess")): 2,
        ((True, "sample"), (False, "limit")): 1,
        ((True, "reversed"), (False, "unavailable")): 1}
    audit = Journal()
    for i in (0, 1, 2, 4, 5):
        row = events[i]
        audit.record(jobs[i], Choice(row["allowed"], row["reason"], row["key"]), meter=row["meter"])
    events[2]["meter"]["parts"].clear()
    jobs[2].notes["of"]["pool"].clear()
    assert audit.rows()[2] == events[3]
    assert audit.settlements("red") == before["reports"]["red"]["settlements"]


@pytest.mark.plan_contract
def test_transfer_pool_boundaries_and_atomic_failure():
    assert configure(dict(cfg, pool_reversals=1)).pool_reversals is False
    with pytest.raises(ValueError, match="^pool_reversals$"):
        configure(dict(pool_cfg, pool_reversals=1))
    old = Studio(cards, refund_cfg)
    old.submit(Job("a", "red", "ink"))
    assert old.submit(_pool("x", ["a"], 2, 1))["reason"] == "unavailable"
    s = Studio(cards, pool_cfg)
    s.run([Job("a", "red", "ink", units=2), Job("b", "blue", "ink")])
    assert s.submit(refund("part", "a"))["meter"]["charged"] == -2
    for i, (names, cap, reason) in enumerate([
        (["a", 1], 4, "unavailable"), (["a"], True, "unavailable"),
        (["b", " a "], 9, "unavailable"), (["a", "a"], 4, "excess"),
        (["a"], 0, "excess"),
    ]):
        row = s.submit(_pool(f"bad{i}", names, cap, 2 if i == 3 else 1, 5))
        assert (row["reason"], row["key"], row["meter"]) == (
            reason, None, dict(period=1, charged=0, left=4))
    assert s.submit(_pool("late", [], -1, 1, 4))["reason"] == "late"
    claim = _pool("ok", ["a", "a", "b"], 2, 1, 5)
    cached = s.submit(claim)
    assert cached["meter"] == dict(period=1, charged=-2, left=6, parts=[
        dict(ticket="a", units=1, amount=2)])
    cached["meter"]["parts"][0].clear()
    claim.notes.clear()
    assert s.budget.reset("red") == 0
    assert s.submit(refund("ok", "b", 90)) == s.journal.rows()[-1]
    assert s.submit(_pool("gone", ["a"], 2, 1, 5))["reason"] == "unavailable"
    assert s.budget.usage() == {"blue": 2}


@pytest.mark.core_logic
def test_transfer_bounded_allocation_oracle():
    from itertools import product

    # Enumerate complete unit vectors, independently of how the ledger finds its plan.
    names = ("v", "z", "a", "b")
    capacities = (2, 1, 2, 2)
    allowed = [f"{name}|red|{name}|Y" for name in names]
    for prices in [(6, 4, 5, 2), (2, 3, 2, 3), (5, 1, 4, 3)]:
        config = dict(pool_cfg, limits={"red": 50}, rates=dict(zip(names, prices)))
        sales = [Job(name, "red", name, units=n, tick=5 if i % 2 == 0 else 0)
                 for i, (name, n) in enumerate(zip(names, capacities))]
        for units, cap in product(range(1, 7), (2, 6, 8, 10, 13, 17, 25)):
            choices = []
            for counts in product(*(range(n + 1) for n in capacities)):
                amounts = [p * k for p, k in zip(prices, counts)]
                if sum(counts) == units and sum(amounts) <= cap:
                    choices.append((sum(amounts), amounts[1] + amounts[3], counts))
            s = Studio(allowed, config)
            s.run(sorted(sales, key=lambda job: job.tick))
            row = s.submit(_pool("x", list(names), cap, units, 5))
            used = 2 * (prices[0] + prices[2])
            if not choices:
                assert (row["reason"], row["meter"]) == (
                    "excess", dict(period=1, charged=0, left=50 - used))
                assert s.budget.usage() == {"red": used}
                continue
            total, credit, vector = max(choices)
            parts = [dict(ticket=t, units=k, amount=p*k)
                     for t, k, p in zip(names, vector, prices) if k]
            assert row["meter"] == dict(period=1, charged=-total, left=50-used+total, parts=parts)
            assert s.budget.usage().get("red", 0) == used - total + credit


@pytest.mark.core_logic
def test_transfer_large_pool_lexicographic_boundary():
    names = [str(i) for i in range(12, 0, -1)]
    config = dict(pool_cfg, limits={"red": 3000}, rates={t: int(t) for t in names})
    s = Studio([f"k{t}|red|{t}|Y" for t in names], config)
    s.run(Job(t, "red", t, units=30) for t in reversed(names))
    result = s.submit(_pool("x", names, 300, 30))
    assert result["meter"] == dict(period=0, charged=-300, left=960, parts=[
        dict(ticket="12", units=24, amount=288), dict(ticket="7", units=1, amount=7),
        dict(ticket="1", units=5, amount=5)])
