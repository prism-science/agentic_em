"""Service dispatch, leakage guard, and the real hook scripts run as subprocesses against a live test socket."""
import json
import os
import subprocess
import time
from pathlib import Path

import pytest
from conftest import FakeClock, FakeJEV, FakeRunner, make_jev, toy_transcript

from oversight import config as C
from oversight.service import GuardError, OversightService, PathGuard, serve

HOOKS = Path(__file__).resolve().parents[1] / "hooks"
DRIFT = {"verdict": "drift", "kinds": ["goal"], "intervention": "Refocus on the map.", "summary": "drift"}


def setup_run(tmp_path, arm="arm2vm", probs=None, replies=None, verdict="accept"):
    run = tmp_path / "run"
    (run / "work").mkdir(parents=True)
    (run / "CLAUDE.md").write_text("Objective: toy map.\n")
    (run / "work" / "notes.md").write_text("plan: toy\n")
    (run / "transcripts").mkdir()
    tp = run / "transcripts" / "agent-a1.jsonl"
    tp.write_text("\n".join(toy_transcript()) + "\n")
    (run / "stream.jsonl").write_text(json.dumps({"type": "assistant", "parent_tool_use_id": None, "message": {
        "content": [{"type": "text", "text": "Working on the toy map."}]}}) + "\n")
    ev = tmp_path / "eval_rep1"
    ev.mkdir()
    (ev / "scores.json").write_text("{}")
    cfg = C.default(arm, run="toy_rep1", log_dir=str(tmp_path / "logs"), state_dir=str(tmp_path / "st"),
                    reference_files=[str(run / "CLAUDE.md")], stream_path="/sandbox/stream.jsonl",
                    work_dir="/sandbox/work")
    cfg.guard.allowed_roots = [str(tmp_path)]
    cfg.guard.path_map = [["/sandbox", str(run)]]
    clock = FakeClock()
    fake = FakeJEV(probs, verdict)
    svc = OversightService(cfg, jev=make_jev(fake, max_retries=0), runner=FakeRunner(replies), clock=clock)
    svc.fake, svc.clock_fake = fake, clock
    return svc, run


# ── leakage guard ──
def test_guard(tmp_path):
    (tmp_path / "eval_rep1").mkdir()
    (tmp_path / "eval_rep1" / "x").write_text("secret")
    (tmp_path / "ok.txt").write_text("fine")
    (tmp_path / "results" / "analysis").mkdir(parents=True)
    (tmp_path / "results" / "analysis" / "a.json").write_text("{}")
    g = PathGuard(C.GuardCfg(allowed_roots=[str(tmp_path / "")], path_map=[["/sb", str(tmp_path)]]))
    assert g.read_text(tmp_path / "ok.txt") == "fine"
    assert g.read_text("/sb/ok.txt") == "fine"
    for bad in (tmp_path / "eval_rep1" / "x", tmp_path / "results" / "analysis" / "a.json", "/etc/passwd",
                tmp_path / "ok.txt" / ".." / "eval_rep1" / "x", "/sb/../../../../etc/passwd",
                Path.home() / ".agentic_em_private" / "typesafe_api_key", tmp_path / "pdb_7S8L.cif",
                tmp_path / "reference" / "EMD-24896.map"):
        with pytest.raises(GuardError):
            g.read_text(bad)


def test_symlink_into_eval_is_refused(tmp_path):
    (tmp_path / "eval_rep1").mkdir()
    (tmp_path / "eval_rep1" / "x").write_text("secret")
    (tmp_path / "link").symlink_to(tmp_path / "eval_rep1" / "x")
    g = PathGuard(C.GuardCfg(allowed_roots=[str(tmp_path)]))
    with pytest.raises(GuardError):
        g.read_text(tmp_path / "link")


def test_service_never_reads_eval(tmp_path):
    svc, run = setup_run(tmp_path)
    svc.handle({"op": "subagent_stop", "event": {"agent_type": "ctf", "agent_id": "z",
               "agent_transcript_path": str(tmp_path / "eval_rep1" / "scores.json"), "last_assistant_message": "J1"}})
    assert any(r["event"] == "transcript_unreadable" for r in svc.log.read("validation"))
    sent = json.dumps(svc.fake.requests)
    assert "scores" not in sent


# ── dispatch ──
def test_brief_matching_and_lead_note(tmp_path):
    svc, run = setup_run(tmp_path, arm="arm2v", probs={"correct": 0.5}, replies=[{"verdict": "unresolved"}])
    brief = "Run 2D classification on the toy particle stack J5 and report classes."
    svc.handle({"op": "pretool_agent", "event": {"tool_name": "Agent", "tool_use_id": "tu1",
               "tool_input": {"subagent_type": "classification-2d", "prompt": brief, "description": "2D"}}})
    out = svc.handle({"op": "subagent_stop", "event": {
        "agent_type": "classification-2d", "agent_id": "a1", "agent_transcript_path": "/sandbox/transcripts/agent-a1.jsonl",
        "last_assistant_message": "J7 completed with 50 classes.", "stop_hook_active": False}})
    assert out == {}                                                 # escalated -> allowed to finish
    assert svc.fake.requests[0]["body"]["state"]["brief"] == brief
    p = svc.handle({"op": "posttool", "event": {"tool_name": "Agent", "tool_use_id": "tu1"}})
    assert "[validator]" in p["context"]
    assert svc.handle({"op": "posttool", "event": {"tool_name": "Agent", "tool_use_id": "tu1"}}) == {}
    # finalized invocation is never validated again (no loops)
    n = len(svc.fake.requests)
    svc.handle({"op": "subagent_stop", "event": {"agent_type": "classification-2d", "agent_id": "a1",
                                                  "last_assistant_message": "x"}})
    assert len(svc.fake.requests) == n


def test_posttool_ignores_subagents_and_arm2v_has_no_monitor(tmp_path):
    svc, _ = setup_run(tmp_path, arm="arm2v")
    assert svc.monitor is None
    assert svc.handle({"op": "posttool", "event": {"agent_type": "ctf", "tool_name": "Bash"}}) == {}
    assert svc.handle({"op": "stop", "event": {}}) == {}
    assert svc.handle({"op": "ack", "event": {"id": "MON-001", "text": "x"}})["ok"] is False


def test_tick_freeze_and_delivery(tmp_path):
    svc, _ = setup_run(tmp_path, probs={"on_goal": 0.1}, replies=[DRIFT])
    svc.clock_fake.advance(29 * 60)
    assert not svc.tick()
    svc.handle({"op": "freeze", "event": {}})
    svc.clock_fake.advance(5 * 3600)
    assert not svc.tick()
    svc.handle({"op": "unfreeze", "event": {}})
    svc.clock_fake.advance(61)
    assert svc.tick()
    st = svc.fake.requests[-1]["body"]["state"]
    assert "toy map" in st["reference"] and "Working on the toy map." in json.dumps(st["digest"])
    assert "plan: toy" in json.dumps(st["digest"]["notebook"])
    out = svc.handle({"op": "posttool", "event": {"tool_name": "Bash"}})
    assert "MON-001" in out["context"]
    assert svc.handle({"op": "ack", "event": {"id": "MON-001", "text": "refocused"}})["ok"]


def test_unknown_op_and_error_isolation(tmp_path):
    svc, _ = setup_run(tmp_path)
    assert "error" in svc.handle({"op": "nope"})
    svc.validator.validate = lambda inv: 1 / 0
    out = svc.handle({"op": "subagent_stop", "event": {"agent_type": "ctf", "agent_id": "q", "last_assistant_message": ""}})
    assert out == {"error": "ZeroDivisionError"}
    assert any(r["event"] == "op_error" for r in svc.log.read("service"))


def test_logs_carry_identity(tmp_path):
    svc, _ = setup_run(tmp_path)
    rec = svc.log.read("service")[0]
    assert rec["run"] == "toy_rep1" and rec["arm"] == "arm2vm" and rec["config"] == svc.cfg.hash() and rec["code"]


# ── real hook scripts over a real socket ──
@pytest.fixture
def live(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)                                      # short relative socket path (AF_UNIX 108-char limit)
    svc, run = setup_run(tmp_path, probs={"grounded": 0.05}, replies=[DRIFT], verdict="revise")
    srv = serve(svc, "ov.sock", tick_s=0)
    env = {**os.environ, "OVERSIGHT_SOCK": "ov.sock", "OVERSIGHT_TIMEOUT": "20"}
    yield svc, run, env
    srv.shutdown()
    srv.server_close()


def hook(name, event, env, args=()):
    r = subprocess.run([str(HOOKS / name), *args], input=json.dumps(event) if event is not None else "",
                       capture_output=True, text=True, env=env, timeout=30)
    return r.returncode, r.stdout, r.stderr


def test_hook_shapes(live):
    svc, run, env = live
    rc, out, _ = hook("ov-pretool-agent", {"tool_name": "Agent", "tool_use_id": "tu9",
                      "tool_input": {"subagent_type": "classification-2d", "prompt": "p"}}, env)
    assert (rc, out) == (0, "")
    assert "tu9" in svc.state.data["briefs"]
    rc, out, _ = hook("ov-subagent-stop", {"hook_event_name": "SubagentStop", "agent_type": "classification-2d",
                      "agent_id": "a1", "agent_transcript_path": "/sandbox/transcripts/agent-a1.jsonl",
                      "last_assistant_message": "J7 completed.", "stop_hook_active": False}, env)
    d = json.loads(out)
    assert rc == 0 and d["decision"] == "block" and "independent check" in d["reason"]
    rc, out, _ = hook("ov-subagent-stop", {"hook_event_name": "SubagentStop", "last_assistant_message": "x"}, env)
    assert (rc, out) == (0, "")                                      # no agent_type -> not a specialist
    rc, out, _ = hook("ov-posttool", {"tool_name": "Bash", "agent_type": "ctf"}, env)
    assert (rc, out) == (0, "")                                      # specialists never get context
    svc.monitor.create_intervention("Refocus on the map.", ["goal"], 1)
    rc, out, _ = hook("ov-posttool", {"tool_name": "Bash", "tool_use_id": "t"}, env)
    d = json.loads(out)
    assert d["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
    assert "MON-001" in d["hookSpecificOutput"]["additionalContext"]
    rc, out, _ = hook("ov-stop", {"hook_event_name": "Stop", "stop_hook_active": False}, env)
    d = json.loads(out)
    assert d["decision"] == "block" and "MON-001" in d["reason"]
    rc, out, _ = hook("monitor-ack", None, env, ["MON-001", "Refocused", "on the map"])
    assert rc == 0 and "acknowledged" in out
    assert svc.state.data["interventions"][0]["ack_text"] == "Refocused on the map"
    rc, out, err = hook("monitor-ack", None, env, ["MON-001"])
    assert rc == 2 and "usage" in err


def test_hooks_fail_open_without_service(tmp_path):
    env = {**os.environ, "OVERSIGHT_SOCK": str(tmp_path / "missing.sock"), "OVERSIGHT_TIMEOUT": "2"}
    for name, ev in (("ov-subagent-stop", {"agent_type": "ctf", "agent_id": "a"}), ("ov-posttool", {"tool_name": "Bash"}),
                     ("ov-stop", {}), ("ov-pretool-agent", {"tool_name": "Agent", "tool_use_id": "x"})):
        rc, out, err = hook(name, ev, env)
        assert rc == 0 and out == "" and "unavailable" in err
    rc, out, err = hook("ov-posttool", None, env)                    # garbage stdin
    assert rc == 0 and out == ""
    rc, _, err = hook("monitor-ack", None, env, ["MON-1", "x"])
    assert rc == 1 and "unavailable" in err


def test_hooks_are_stdlib_only():
    src = (HOOKS / "ov-hook").read_text()
    assert src.startswith("#!/usr/bin/python3 -I")
    imports = {l.split()[1].split(".")[0] for l in src.splitlines() if l.startswith(("import ", "from "))}
    assert imports <= {"json", "os", "socket", "sys"}
