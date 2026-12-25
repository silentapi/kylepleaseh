"""Paid-provider gate: no billable call without an exact, unconsumed, untampered approval."""
import importlib

import pytest


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("STUDIO_CACHE", str(tmp_path / "cache"))
    monkeypatch.setenv("STUDIO_APPROVALS", str(tmp_path / "approvals"))
    import studio.approvals as ap
    import studio.audio.plan as pl
    import studio.audio.tts as tts
    importlib.reload(tts)
    importlib.reload(ap)
    importlib.reload(pl)
    tts.MockPaidProvider.calls.clear()
    return tts, ap, pl


LINES = [{"id": "l1", "speaker": "nar", "text": "In this town numbers matter."},
         {"id": "l2", "speaker": "bob", "text": "Mine went up."}]
CAST = {"nar": {"voice": "v_nar"}, "bob": {"voice": "v_bob"}}


def approve(ap, plan, items):
    from studio.common.io import hash_obj
    scope = {"plan": plan, "items": items}
    return ap.record("voice_batch", "prod_test", "r1", {"batch_plan": hash_obj(plan)}, scope, "yes, go ahead")


def test_unapproved_paid_call_refused(env):
    tts, ap, pl = env
    plan = pl.build_plan(LINES, CAST, "mock_elevenlabs")
    req = pl.plan_requests(plan)[0]
    with pytest.raises(tts.PaidCallRefused):
        tts.synthesize(req, approval=None)
    assert tts.MockPaidProvider.calls == []


def test_approved_batch_runs_once_then_caches(env):
    tts, ap, pl = env
    plan = pl.build_plan(LINES, CAST, "mock_elevenlabs")
    assert plan["billable_items"] == 2 and plan["estimated_cost"] == "unknown"
    a = approve(ap, plan, [i["key"] for i in plan["items"]])
    reqs = pl.plan_requests(plan)
    r1 = tts.synthesize(reqs[0], approval=a)
    assert r1["cache"] == "miss" and r1["samples"] > 0 and r1["words"][0]["text"] == "In"
    assert tts.synthesize(reqs[0], approval=None)["cache"] == "hit"  # cache hits need no approval
    assert len(tts.MockPaidProvider.calls) == 1
    plan2 = pl.build_plan(LINES, CAST, "mock_elevenlabs")
    assert plan2["items"][0]["cache_hit"] and plan2["billable_items"] == 1


def test_item_outside_scope_and_reuse_refused(env, tmp_path):
    tts, ap, pl = env
    plan = pl.build_plan(LINES, CAST, "mock_elevenlabs")
    a = approve(ap, plan, [plan["items"][0]["key"]])
    reqs = pl.plan_requests(plan)
    with pytest.raises(tts.PaidCallRefused):
        tts.synthesize(reqs[1], approval=a)
    tts.synthesize(reqs[0], approval=a)
    # simulate a lost cache: regenerating an already-consumed item needs a new approval
    import shutil
    shutil.rmtree(tts.CACHE)
    with pytest.raises(tts.PaidCallRefused):
        tts.synthesize(reqs[0], approval=a)


def test_forged_or_tampered_approval_refused(env):
    tts, ap, pl = env
    plan = pl.build_plan(LINES, CAST, "mock_elevenlabs")
    req = pl.plan_requests(plan)[0]
    forged = {"id": "voice_batch-deadbeef", "kind": "voice_batch", "production": "prod_test",
              "digests": {"batch_plan": "x"}, "scope": {"plan": plan, "items": [req.key()]}}
    with pytest.raises(tts.PaidCallRefused):
        tts.synthesize(req, approval=forged)
    a = approve(ap, plan, [plan["items"][0]["key"]])
    tampered = {**a, "scope": {**a["scope"], "items": [i["key"] for i in plan["items"]]}}
    with pytest.raises(tts.PaidCallRefused):
        tts.synthesize(pl.plan_requests(plan)[1], approval=tampered)
    assert tts.MockPaidProvider.calls == []


def test_approval_requires_quote_and_is_append_only(env):
    tts, ap, pl = env
    with pytest.raises(ap.ApprovalError):
        ap.record("preview", "p", "r", {"x": "1"}, {}, "  ")
    ap.record("preview", "p", "r", {"x": "1"}, {}, "approved")
    with pytest.raises(ap.ApprovalError):
        ap.record("preview", "p", "r", {"x": "1"}, {}, "approved")
    assert ap.require("p", "preview", {"x": "1"})
    with pytest.raises(ap.ApprovalError, match="stale"):
        ap.require("p", "preview", {"x": "2"})


def test_fixture_harness_refused_for_real_productions(env):
    tts, ap, pl = env
    with pytest.raises(ap.ApprovalError):
        ap.record_fixture("storyboard", "first_story", "r1", {"x": "1"}, {})
    rec = ap.record_fixture("storyboard", "fixture_m5", "r1", {"x": "1"}, {})
    assert rec["operator"] == "test-harness" and "NOT a human approval" in rec["operator_statement"]


def test_resample_setting_speeds_up_and_rescales_words(env):
    tts, ap, pl = env
    base = tts.VoiceRequest("mock_elevenlabs", "v", "Huss huss huss huss", "m")
    fast = tts.VoiceRequest("mock_elevenlabs", "v", "Huss huss huss huss", "m", (("resample", 1.25),))
    assert base.key() != fast.key()
    from studio.common.io import hash_obj
    plan = {"items": [base.key(), fast.key()]}
    appr = ap.record("voice_batch", "prod_test", "r1", {"batch_plan": hash_obj(plan)},
                     {"plan": plan, "items": [base.key(), fast.key()]}, "yes")
    a = tts.synthesize(base, approval=appr)
    b = tts.synthesize(fast, approval=appr)
    assert abs(b["samples"] - a["samples"] / 1.25) < 0.01 * a["samples"]
    for wa, wb in zip(a["words"], b["words"]):
        assert abs(wb["start_sample"] - wa["start_sample"] / 1.25) <= 2
        assert abs(wb["end_sample"] - wa["end_sample"] / 1.25) <= 2
    bad = tts.VoiceRequest("mock_elevenlabs", "v", "x", "m", (("resample", 3.0),))
    with pytest.raises(ValueError):
        tts.synthesize(bad, approval=ap.record("voice_batch", "prod_test", "r1", {"batch_plan": hash_obj({"items": [bad.key()]})},
                                               {"plan": {"items": [bad.key()]}, "items": [bad.key()]}, "yes"))
    assert tts.MockPaidProvider.calls.count("x") == 0  # refused before the provider call
