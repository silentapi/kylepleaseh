import random

import pytest
from hypothesis import given, settings, strategies as st

from studio.compiler.production import CompileError, compile_production, state_timeline
from studio.schemas.models import Production, Shot, load

PROD = load(Production, "tests/fixtures/m5/production.yaml")


def ev(i, frame, amount=1, prio=0, actor="ada", typ="increment_state"):
    e = {"type": typ, "actor": actor, "key": "count"}
    e["amount" if typ == "increment_state" else "value"] = amount
    return {"id": f"e{i}", "global_frame": frame, "priority": prio, "effects": [e]}


@given(st.lists(st.tuples(st.integers(0, 199), st.integers(-3, 5), st.integers(-2, 2)), min_size=0, max_size=25),
       st.randoms())
@settings(max_examples=60, deadline=None)
def test_order_independent_and_exactly_once(raw, rnd):
    events = [ev(i, f, a, p) for i, (f, a, p) in enumerate(raw)]
    shuffled = events[:]
    rnd.shuffle(shuffled)
    a = state_timeline(PROD, events, 200)
    b = state_timeline(PROD, shuffled, 200)
    assert a == b
    assert a["ada"]["count"][-1] == 3 + sum(x[1] for x in raw)  # each increment applied exactly once
    for f in range(200):  # value at f includes exactly the events at frames <= f
        assert a["ada"]["count"][f] == 3 + sum(x[1] for x in raw if x[0] <= f)


def test_set_vs_increment_same_frame_uses_priority_then_id():
    e1 = ev(1, 10, 100, prio=1, typ="set_state")
    e2 = ev(2, 10, 5, prio=0)
    t = state_timeline(PROD, [e1, e2], 20)["ada"]["count"]
    assert t[9] == 3 and t[10] == 100  # +5 (prio 0) first, then set to 100


def test_duplicate_and_out_of_range_rejected():
    with pytest.raises(CompileError):
        state_timeline(PROD, [ev(1, 5), ev(1, 6)], 20)
    with pytest.raises(CompileError):
        state_timeline(PROD, [ev(1, 20)], 20)


def test_shots_cut_preserves_state_and_actor_transform():
    shots = [load(Shot, f"tests/fixtures/m5/shot_00{i}.yaml") for i in (1, 2)]
    r = compile_production(PROD, shots, None, "estimate")["timeline"]
    s2 = r["shots"][1]
    assert s2["snapshot_in"]["state"]["ada"]["count"] == 4  # incremented in shot 1
    loc = s2["snapshot_in"]["actors"]["ada"]["loc"]
    assert abs(loc[0]) < 1e-6 and abs(loc[1] - 0.5) < 1e-6  # where shot 1's walk ended


def test_continue_without_previous_shot_rejected():
    s2 = load(Shot, "tests/fixtures/m5/shot_002.yaml")
    with pytest.raises(CompileError):
        compile_production(PROD, [s2], None, "estimate")
