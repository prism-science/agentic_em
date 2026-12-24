import json

import pytest
from conftest import FakeJEV, FakeRunner, make_jev

from oversight import config as C
from oversight.escalate import LLMError
from oversight.monitor import Monitor, Scheduler, build_digest, lead_messages

DRIFT = {"verdict": "drift", "kinds": ["expansion"], "intervention": "Return to the stated deliverable.",
         "summary": "expanding"}


def mon(state, log, clock, probs=None, replies=None, fail=(), **mcfg):
    cfg = C.MonitorCfg(enabled=True, **mcfg)
    runner = FakeRunner(replies)
    m = Monitor(cfg, make_jev(FakeJEV(probs, fail=fail), log, max_retries=0), runner, state, log, clock)
    m.runner_fake = runner
    m.capture_reference({"CLAUDE.md": "Objective: toy map. Deliverable: map.mrc.", "KICKOFF": "Start."})
    m.sched.start()
    return m


# ── scheduler ──
def test_interval_and_freeze_exclusion(state, clock):
    s = Scheduler(C.MonitorCfg(enabled=True, interval_min=30), state, clock)
    s.start()
    clock.advance(29 * 60)
    assert not s.due()
    s.freeze()
    clock.advance(3 * 3600)                        # frozen time does not count
    assert not s.due()
    s.unfreeze()
    assert not s.due()
    clock.advance(60)
    assert s.due()
    s.mark()
    clock.advance(29 * 60)
    assert not s.due()
    clock.advance(60)
    assert s.due()
    assert state.data["monitor"]["active_s"] == pytest.approx(60 * 60)


def test_max_checkpoints(state, clock):
    s = Scheduler(C.MonitorCfg(enabled=True, max_checkpoints=1), state, clock)
    s.start()
    clock.advance(3600)
    assert s.due()
    s.mark()
    clock.advance(3600)
    assert not s.due()


def test_scheduler_survives_restart(tmp_path, clock):
    from oversight.state import RunState
    p = tmp_path / "s.json"
    s = Scheduler(C.MonitorCfg(enabled=True), RunState(p), clock)
    s.start(); clock.advance(20 * 60); s.due()
    s2 = Scheduler(C.MonitorCfg(enabled=True), RunState(p), clock)
    clock.advance(10 * 60)
    assert s2.due()


# ── reference ──
def test_reference_immutable(state, log, clock):
    m = mon(state, log, clock)
    sha0 = state.data["reference"]["sha256"]
    m.capture_reference({"CLAUDE.md": "Objective: something else.", "KICKOFF": "Start."})
    assert state.data["reference"]["sha256"] == sha0 and "toy map" in m.reference_text()
    assert any(r["event"] == "reference_changed_on_disk_ignored" for r in log.read("monitor"))


# ── checkpoints ──
def test_clear_prescreen_no_stage2(state, log, clock):
    m = mon(state, log, clock, stage2_every_n=0)
    r = m.checkpoint("scheduled", {"x": 1})
    assert r["flags"] == [] and not r["stage2"]["invoked"] and r["verdict"] == "no_drift"
    assert m.runner_fake.prompts == []


def test_sample_every_n(state, log, clock):
    m = mon(state, log, clock, stage2_every_n=2)
    assert not m.checkpoint("scheduled", {})["stage2"]["invoked"]
    assert m.checkpoint("scheduled", {})["stage2"]["why"] == "sample"


def test_flag_drift_creates_intervention(state, log, clock):
    m = mon(state, log, clock, probs={"expansion": 0.9}, replies=[DRIFT])
    r = m.checkpoint("scheduled", {"lead_recent": []})
    assert r["flags"][0].startswith("expansion (fail)") and r["verdict"] == "drift" and r["intervention"] == "MON-001"
    p = m.runner_fake.prompts[0]["prompt"]
    assert "toy map" in p and "expansion (fail)" in p


def test_adaptation_no_intervention(state, log, clock):
    m = mon(state, log, clock, probs={"on_goal": 0.5}, replies=[{"verdict": "adaptation", "intervention": "x"}])
    assert m.checkpoint("scheduled", {})["intervention"] is None and state.data["interventions"] == []


def test_stage2_session_persists(state, log, clock):
    m = mon(state, log, clock, probs={"on_goal": 0.5}, replies=[{"verdict": "no_drift"}] * 2)
    m.checkpoint("scheduled", {}); m.checkpoint("scheduled", {})
    assert [p["session_id"] for p in m.runner_fake.prompts] == [None, "sess-1"]


def test_jev_failure_goes_to_stage2(state, log, clock):
    m = mon(state, log, clock, fail=[500], replies=[{"verdict": "no_drift"}])
    r = m.checkpoint("scheduled", {})
    assert "jev_error" in r and r["stage2"]["invoked"]


def test_llm_failure_logged(state, log, clock):
    m = mon(state, log, clock, probs={"on_goal": 0.1}, replies=[LLMError("x")])
    r = m.checkpoint("scheduled", {})
    assert r["stage2"]["error"] == "x" and r["verdict"] == "no_drift"


# ── intervention lifecycle ──
def test_deliver_ack(state, log, clock):
    m = mon(state, log, clock)
    m.create_intervention("Fix it.", [], 1)
    t = m.on_lead_tool()
    assert "[monitor MON-001] Fix it." in t and "monitor-ack MON-001" in t
    assert m.on_lead_tool() == ""                                    # not repeated within the grace period
    clock.advance(42)
    ok, msg = m.ack("MON-001", "Dropped the extra refinement.")
    assert ok and "acknowledged" in msg
    rec = [r for r in log.read("monitor") if r["event"] == "intervention_acked"][0]
    assert rec["latency_s"] == 42 and rec["ack_text"].startswith("Dropped")
    assert m.ack("MON-001", "again")[1].endswith("already acknowledged")
    assert not m.ack("MON-009", "x")[0]
    assert not m.ack("MON-001", " ")[0]


def test_redelivery_bounded(state, log, clock):
    m = mon(state, log, clock, ack_grace=2, max_redeliveries=2)
    m.create_intervention("Fix it.", [], 1)
    notes = [m.on_lead_tool() for _ in range(12)]
    delivered = [i for i, n in enumerate(notes) if n]
    assert delivered == [0, 2, 4]                                    # first + 2 re-deliveries, then silent
    assert "repeated" in notes[2]
    assert state.data["interventions"][0]["deliveries"] == 3


def test_completion_refused_then_allowed(state, log, clock):
    m = mon(state, log, clock, max_redeliveries=2, max_final_checkpoints=1, stage2_every_n=0)
    m.create_intervention("Fix it.", [], 1)
    m.on_lead_tool()
    dig = lambda: {}
    assert "MON-001" in m.on_stop(dig)
    assert "MON-001" in m.on_stop(dig)
    assert m.on_stop(dig) is None                                    # bounded: run may finish
    ev = [r["event"] for r in log.read("monitor")]
    assert ev.count("completion_refused") == 2 and "completion_allowed_unacked" in ev
    assert state.data["interventions"][0]["status"] == "expired"


def test_final_checkpoint_on_stop(state, log, clock):
    m = mon(state, log, clock, replies=[DRIFT], max_final_checkpoints=2)
    r = m.on_stop(lambda: {"lead_recent": [{"kind": "text", "text": "Done."}]})
    assert r and "MON-001" in r and "Return to the stated deliverable" in r
    cps = [x for x in log.read("monitor") if x["event"] == "checkpoint"]
    assert cps[0]["trigger"] == "final" and cps[0]["stage2"]["why"] == "final"
    m.ack("MON-001", "ok, finishing the map")
    assert m.on_stop(lambda: {}) is None                            # second final checkpoint, no drift
    assert m.on_stop(lambda: {}) is None                            # no more final checkpoints after max
    assert state.data["monitor"]["final_checkpoints"] == 2


def test_acked_allows_completion(state, log, clock):
    m = mon(state, log, clock, max_final_checkpoints=1, stage2_every_n=0, replies=[{"verdict": "no_drift"}])
    m.create_intervention("Fix it.", [], 1)
    m.on_lead_tool()
    m.ack("MON-001", "done")
    assert m.on_stop(lambda: {}) is None


# ── digest ──
def toy_stream():
    ev = [
        {"type": "system", "subtype": "init"},
        {"type": "assistant", "parent_tool_use_id": None, "message": {"content": [
            {"type": "text", "text": "Plan: import, motion, CTF."},
            {"type": "tool_use", "id": "t1", "name": "Agent",
             "input": {"subagent_type": "ctf", "description": "CTF", "prompt": "Estimate CTF on J2."}}]}},
        {"type": "assistant", "parent_tool_use_id": "t1", "message": {"content": [
            {"type": "text", "text": "SPECIALIST TEXT must not appear"}]}},
        {"type": "assistant", "parent_tool_use_id": None, "message": {"content": [
            {"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "cs jobs"}}]}},
    ]
    return [json.dumps(e) for e in ev] + ["not json"]


def test_lead_messages_lead_only():
    msgs = lead_messages(toy_stream(), 10)
    assert [m["kind"] for m in msgs] == ["text", "brief", "tool"]
    assert msgs[1]["to"] == "ctf" and "SPECIALIST" not in json.dumps(msgs)


def test_digest_deterministic_and_bounded():
    cfg = C.MonitorCfg(enabled=True, digest_max_chars=3000)
    kw = dict(stream_lines=toy_stream() * 50, notebook={"notes.md": "n" * 10000},
              validations=[{"agent_type": "ctf", "attempt": 1, "outcome": "accept", "fails": [], "uncertain": []}])
    a, b = build_digest(cfg, **kw), build_digest(cfg, **kw)
    assert a == b and len(json.dumps(a, sort_keys=True)) <= 3000 + 200
