import json

import pytest
from conftest import FakeJEV, FakeRunner, make_jev, toy_transcript

from oversight import config as C
from oversight.escalate import Escalator, LLMError, parse_json_obj
from oversight.validator import (Invocation, Validator, classify, deterministic_checks, fit_evidence,
                                 parse_transcript)

REPORT = "Ran 2D classification J7 on J5; J7 completed with 50 classes. Recommend selecting 12 good classes."


def inv(aid="a1", report=REPORT, **kw):
    brief, calls = parse_transcript(toy_transcript())
    return Invocation(agent_type="classification-2d", agent_id=aid, report=report, brief=brief, evidence=calls, **kw)


def mk(state, log, probs=None, verdict="accept", fail=(), replies=None, lookup=None, **vcfg):
    cfg = C.ValidatorCfg(**vcfg)
    jev = make_jev(FakeJEV(probs, verdict, fail), log, max_retries=0)
    runner = FakeRunner(replies)
    v = Validator(cfg, jev, Escalator(runner, log), state, log, lookup)
    v.runner = runner
    return v


# ── decision rule boundaries ──
@pytest.mark.parametrize("p,want,label", [
    (0.7, "high", "pass"), (0.69, "high", "uncertain"), (0.3, "high", "fail"), (0.31, "high", "uncertain"),
    (0.3, "low", "pass"), (0.7, "low", "fail"), (0.5, "low", "uncertain"), (1.0, "high", "pass"), (0.0, "high", "fail"),
])
def test_classify(p, want, label):
    assert classify(p, want, 0.7, 0.3)[1] == label


def test_accept_all_pass(state, log):
    d = mk(state, log).validate(inv())
    assert (d.action, d.outcome) == ("accept", "accept")
    rec = log.read("validation")[-1]
    assert rec["criteria"]["assumptions"]["label"] == "pass"           # want-low inverted
    assert rec["verdict"]["choice"] == "accept" and rec["jev"]["model"] == "jev-1.14.0"
    assert rec["jev"]["cost_usd"] > 0 and "latency_s" in rec


def test_one_batched_request_with_all_criteria(state, log):
    v = mk(state, log)
    v.validate(inv())
    reqs = v.jev.transport.requests
    assert len(reqs) == 1
    assert set(reqs[0]["body"]["questions"]) == {c.key for c in C.VALIDATOR_CRITERIA} | {"verdict"}
    st = reqs[0]["body"]["state"]
    assert set(st) >= {"brief", "final_report", "evidence", "specialist_role", "access_rules"}


def test_revise_then_counter_then_escalate(state, log):
    v = mk(state, log, probs={"grounded": 0.1}, verdict="revise",
           replies=[{"verdict": "unresolved", "feedback": "check J7 class count"}])
    d1 = v.validate(inv())
    assert d1.action == "revise" and "revision 1 of at most 2" in d1.reason and "supported by the tool outputs" in d1.reason
    d2 = v.validate(inv())
    assert d2.action == "revise" and "revision 2" in d2.reason
    d3 = v.validate(inv())                                    # max_revisions reached -> escalate -> LLM -> orchestrator
    assert d3.action == "accept" and d3.outcome == "orchestrator"
    assert "classification-2d" in d3.lead_note and "check J7 class count" in d3.lead_note
    assert state.data["revisions"]["a1"] == 2 and state.data["counts"]["escalations"] == 1
    assert [r["outcome"] for r in log.read("validation")] == ["revise", "revise", "orchestrator"]


def test_revision_counter_is_per_invocation(state, log):
    v = mk(state, log, probs={"completed": 0.1}, verdict="revise", max_revisions=1)
    assert v.validate(inv("a1")).action == "revise"
    assert v.validate(inv("a2")).action == "revise"
    assert v.validate(inv("a1")).outcome in ("orchestrator", "llm_accept")


def test_max_revisions_zero_never_blocks(state, log):
    v = mk(state, log, probs={"completed": 0.1}, verdict="revise", max_revisions=0,
           replies=[{"verdict": "revise", "feedback": "x"}])
    d = v.validate(inv())
    assert d.action == "accept" and d.outcome == "orchestrator"


def test_uncertain_escalates_llm_accept(state, log):
    v = mk(state, log, probs={"correct": 0.5}, replies=[{"verdict": "accept", "rationale": "fine"}])
    d = v.validate(inv())
    assert (d.action, d.outcome) == ("accept", "llm_accept") and d.lead_note == ""
    assert v.runner.prompts[0]["purpose"] == "validator_escalation"
    assert "Unclear:" in v.runner.prompts[0]["prompt"]


def test_uncertain_escalates_llm_revise(state, log):
    v = mk(state, log, probs={"correct": 0.5}, replies=[{"verdict": "revise", "feedback": "rerun with 100 classes"}])
    d = v.validate(inv())
    assert d.action == "revise" and d.outcome == "llm_revise" and "rerun with 100 classes" in d.reason


def test_llm_error_falls_to_orchestrator(state, log):
    v = mk(state, log, probs={"correct": 0.5}, replies=[LLMError("boom")])
    d = v.validate(inv())
    assert d.outcome == "orchestrator" and log.read("validation")[-1]["escalation"]["llm_error"] == "boom"


def test_escalate_to_orchestrator_skips_llm(state, log):
    v = mk(state, log, probs={"correct": 0.5}, escalate_to="orchestrator")
    assert v.validate(inv()).outcome == "orchestrator" and v.runner.prompts == []


def test_verdict_disagreement_escalates(state, log):
    v = mk(state, log, probs={"downstream": 0.2}, verdict="accept", replies=[{"verdict": "accept"}])
    d = v.validate(inv())
    assert d.outcome == "llm_accept" and log.read("validation")[-1]["verdict_disagreement"]
    v2 = mk(state, log, probs={"downstream": 0.2}, verdict="accept", escalate_on_verdict_disagreement=False)
    assert v2.validate(inv("b")).action == "revise"


def test_max_escalations_skips_llm(state, log):
    v = mk(state, log, probs={"correct": 0.5}, max_escalations=1, replies=[{"verdict": "accept"}] * 3)
    v.validate(inv("a"))
    d = v.validate(inv("b"))
    assert d.outcome == "orchestrator" and len(v.runner.prompts) == 1


def test_max_validations_log_only(state, log):
    v = mk(state, log, max_validations=1)
    v.validate(inv("a"))
    d = v.validate(inv("b"))
    assert d.outcome == "log_only" and len(v.jev.transport.requests) == 1


# ── deterministic checks ──
def lookup_table(t):
    return lambda uid: t.get(uid)


def test_nonexistent_job_forces_revise_even_if_jev_passes(state, log):
    v = mk(state, log, lookup=lookup_table({"J5": {"exists": True, "status": "completed"},
                                            "J7": {"exists": False}}))
    d = v.validate(inv())
    assert d.action == "revise" and "J7 is cited in the report but does not exist" in d.reason


def test_status_mismatch(state, log):
    v = mk(state, log, lookup=lookup_table({"J7": {"exists": True, "status": "failed"}}))
    d = v.validate(inv())
    assert d.action == "revise" and "status is failed" in d.reason


def test_no_job_ids_in_report(state, log):
    det = deterministic_checks(inv(report="All done, classes look good."), None)
    assert any(x["check"] == "report_lists_jobs" and x["ok"] is False for x in det)


def test_unseen_uid_is_warning_only(state, log):
    det = deterministic_checks(inv(report=REPORT + " Compare with J99."), None)
    w = [x for x in det if x.get("uid") == "J99"]
    assert w and w[0]["ok"] is None
    assert mk(state, log).validate(inv(report=REPORT + " Compare with J99.")).action == "accept"


def test_lookup_unavailable_skips(state, log):
    assert mk(state, log, lookup=lambda uid: None).validate(inv()).action == "accept"


# ── JEV failure fallback ──
def test_jev_failure_accept_with_note(state, log):
    d = mk(state, log, fail=[503]).validate(inv())
    assert d.outcome == "fallback_accept" and state.data["counts"]["jev_failures"] == 1


def test_jev_failure_with_deterministic_fail_revises(state, log):
    v = mk(state, log, fail=[503], lookup=lookup_table({"J7": {"exists": False}}))
    d = v.validate(inv())
    assert d.action == "revise" and log.read("validation")[-1]["fallback"] == "deterministic_only"


def test_jev_failure_escalate_mode(state, log):
    v = mk(state, log, fail=[503], on_jev_failure="escalate", replies=[{"verdict": "accept"}])
    assert v.validate(inv()).outcome == "llm_accept"


# ── evidence ──
def test_parse_transcript():
    brief, calls = parse_transcript(toy_transcript())
    assert brief.startswith("Run 2D classification") and len(calls) == 2
    assert calls[1]["output"] == "J7 status: completed; 50 classes" and calls[0]["tool"] == "Bash"


def test_fit_evidence_respects_budget():
    calls = [{"tool": "Bash", "input": {"command": "x"}, "output": "y" * 20000} for _ in range(100)]
    out, trunc = fit_evidence(calls, 50000)
    assert trunc and len(json.dumps(out)) <= 50000
    assert any("omitted" in c["output"] for c in out)
    assert out[0]["tool"] == "Bash" and out[-1]["tool"] == "Bash"


def test_state_fits_jev_budget(state, log):
    v = mk(state, log)
    big = inv()
    big.evidence = [{"tool": "Bash", "input": "x", "output": "z" * 50000}] * 200
    v.validate(big)
    body = json.dumps(v.jev.transport.requests[0]["body"])
    assert len(body) < 64000 * 3.5


def test_parse_json_obj():
    assert parse_json_obj('blah {"verdict": "accept", "x": "a}b"} tail')["verdict"] == "accept"
    assert parse_json_obj('```json\n{"verdict": "revise"}\n```')["verdict"] == "revise"
    assert parse_json_obj('{bad} then {"v": 1}')["v"] == 1
    with pytest.raises(LLMError):
        parse_json_obj("no json here")


def test_escalator_bad_reply_is_unresolved(log):
    e = Escalator(FakeRunner(["I think it is fine"]), log)
    assert e.review({}, [])["verdict"] == "unresolved"
