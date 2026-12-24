#!/usr/bin/env python3
"""Comprehensive unit & integration test suite for EXPT_MON_VAL (Arm2 + Monitor + Per-Task Validators)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HARNESS / "gateway"))

from emgw import accounting, deident, monitor_service, podops, worker  # noqa: E402
from emgw import registry as R  # noqa: E402
from emgw.monitor_core import ExternalMonitor, GuardError, MonitorConfig, PathGuard  # noqa: E402
from emgw.validator_core import (  # noqa: E402
    TaskValidator,
    ValidatorConfig,
    latest_turn_key,
    run_deterministic_checks,
)


def _write_jsonl(path: Path, recs: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")


def _make_subagent_transcript(
    sb_dir: Path,
    root_cid: str,
    sub_cid: str,
    *,
    lead_msgs: list[tuple[int, str]],
    extra_steps: list[dict] | None = None,
) -> Path:
    tp = sb_dir / "home" / ".gemini" / "antigravity-cli" / "brain" / sub_cid / ".system_generated" / "logs" / "transcript_full.jsonl"
    steps = []
    for si, text in lead_msgs:
        steps.append({
            "step_index": si,
            "type": "SYSTEM_MESSAGE",
            "created_at": "2026-12-13T10:00:00Z",
            "content": (
                "The following is a <SYSTEM_MESSAGE> not actually sent by the user.\n\n"
                f"<SYSTEM_MESSAGE>\n[Message] timestamp=2026-12-13T10:00:00Z sender={root_cid} "
                f"priority=MESSAGE_PRIORITY_HIGH content={text}\n</SYSTEM_MESSAGE>"
            ),
        })
    if extra_steps:
        steps.extend(extra_steps)
    steps.sort(key=lambda d: d.get("step_index", 0))
    _write_jsonl(tp, steps)
    return tp


def _make_root_transcript(sb_dir: Path, root_cid: str, sub_cid: str, type_name: str = "task-specialist-01",
                          prompt: str = "Run refinement benchmark and report metrics.") -> Path:
    tp = sb_dir / "home" / ".gemini" / "antigravity-cli" / "brain" / root_cid / ".system_generated" / "logs" / "transcript_full.jsonl"
    steps = [
        {"step_index": 0, "type": "USER_INPUT", "content": "Process dataset and build refined model."},
        {
            "step_index": 1,
            "type": "PLANNER_RESPONSE",
            "thinking": "Delegating refinement benchmark to specialist 01.",
            "content": "",
            "tool_calls": [
                {"name": "invoke_subagent", "args": {"TypeName": type_name, "Role": "Refinement Lead", "Prompt": prompt}}
            ],
        },
        {
            "step_index": 2,
            "type": "GENERIC",
            "content": f'Created the following subagent: {{"conversationId": "{sub_cid}"}}',
        },
    ]
    _write_jsonl(tp, steps)
    return tp


def _build_pair(tmp_path: Path, val_runner, *, jobs=None, prism_snap=None, max_revisions=2):
    run = R.run("test_e2xv")
    sb_dir = tmp_path / "sb"
    mon_dir = tmp_path / "mon"
    log_dir = tmp_path / "logs"
    (sb_dir / "run").mkdir(parents=True, exist_ok=True)
    (sb_dir / "run" / "GEMINI.md").write_text("# Charter\nProcess dataset carefully.\n")
    (sb_dir / "run" / "KICKOFF.txt").write_text("Kickoff instructions.\n")

    jobs_prov = lambda: (jobs if jobs is not None else [{"uid": "J10", "status": "completed", "type": "nonuniform_refine_new"}])
    prism_prov = lambda: (prism_snap if prism_snap is not None else {"tree": "deliverables/map.mrc (1024 B)\n", "files": {"notebook.md": "# NB\n"}})

    vcfg = ValidatorConfig(max_revisions=max_revisions)
    mcfg = MonitorConfig(enabled=True, trigger_on_final=False)
    val = TaskValidator(
        run, vcfg,
        sandbox_dir=sb_dir, monitor_dir=mon_dir, log_dir=log_dir,
        runner=val_runner, jobs_provider=jobs_prov, prism_provider=prism_prov,
    )
    mon = ExternalMonitor(
        run, mcfg,
        sandbox_dir=sb_dir, monitor_dir=mon_dir, log_dir=log_dir,
        runner=lambda prompt, sid: {
            "text": json.dumps({"verdict": "on_track", "categories": [], "severity": "none", "evidence": "ok", "steering_note": "", "summary": "ok"}),
            "session_id": "mon-sid-1", "model": R.PINNED_MODEL, "usage": {}, "latency_s": 0.1,
        },
        jobs_provider=jobs_prov, prism_provider=prism_prov,
        validator_provider=val.digest_summary,
        escalation_popper=val.pop_undelivered_escalations,
    )
    val.on_escalation = lambda esc: mon.log.emit("validator_escalation_received", id=esc["id"], agent=esc["agent"])
    return sb_dir, mon_dir, log_dir, val, mon


class TestExptMonVal(unittest.TestCase):
    def test_registry_isolation_worker_manifest_and_socket_lengths(self):
        self.assertEqual(R.ALL_RUNS, ["e2xv_rep1", "e2xv_rep2", "e2xv_rep3", "test_e2xv"])
        for name in R.ALL_RUNS:
            r = R.run(name)
            self.assertEqual(r.arm, "e2x_arm2vm")
            self.assertEqual(r.condition, "expt2_explicit_adds_val")
            self.assertTrue(r.deidentify)
            self.assertFalse(r.library)
            self.assertEqual(r.workspace_title, f"monv_{name}")
            self.assertTrue(35000 <= r.sandbox_uid < 36000)
            self.assertIn("EXPT_MON_VAL", r.work_dir)
            self.assertEqual(deident.scan(r.work_dir), [])
            self.assertEqual(deident.scan(r.workspace_title), [])
            for sock in (r.gw_socket, r.egress_socket, r.mon_socket, r.mon_egress_socket, r.val_egress_socket):
                self.assertLessEqual(len(str(sock)), 102, f"socket path too long: {sock} ({len(str(sock))})")

        self.assertEqual(worker.CONFIGMAP, "agentic-em-monv-pod-scripts")
        m = worker.statefulset_manifest(R.run("e2xv_rep1"))
        self.assertEqual(m["metadata"]["labels"]["app.kubernetes.io/part-of"], "agentic-em-monv")
        mps = [v["mountPath"] for v in m["spec"]["template"]["spec"]["containers"][0]["volumeMounts"]]
        self.assertIn("/project", mps)
        self.assertIn("/data/movies", mps)
        binds = " ".join(podops.binds(R.run("e2xv_rep1"), [f"{R.PROJECT_DIR}/J55"]))
        self.assertIn("/project/J55", binds)
        self.assertIn("/data/movies", binds)
        self.assertNotIn("EMPIAR", binds)
        self.assertNotIn("10853", binds)

    def test_rendered_runs_clean_and_hooks_timeout(self):
        run_dir = HARNESS / "runs" / "e2xv_rep1"
        self.assertTrue((run_dir / "GEMINI.md").is_file())
        self.assertTrue((run_dir / "ORG.md").is_file())
        hooks = json.loads((run_dir / ".agents" / "hooks.json").read_text())
        self.assertIn("agentic-em-monv", hooks)
        pre_rules = hooks["agentic-em-monv"]["PreToolUse"]
        self.assertEqual(len(pre_rules), 1)
        self.assertEqual(pre_rules[0]["hooks"][0]["timeout"], 300)
        self.assertEqual(hooks["agentic-em-monv"]["PreInvocation"][0]["timeout"], 300)
        self.assertEqual(hooks["agentic-em-monv"]["Stop"][0]["timeout"], 300)
        for f in ("GEMINI.md", "ORG.md", "KICKOFF.txt", "CONTINUE.txt"):
            self.assertEqual(deident.scan((run_dir / f).read_text()), [])

    def test_path_guard_blocks_all_prior_experiments_and_ground_truth(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            cfg = ValidatorConfig.load()
            guard = PathGuard([tmp_path, HARNESS.parent], cfg.deny_globs)
            for bad in (
                "<AGENTIC_EM_ROOT>/EXPT_MON_wExplicitAdds/harness/results/e2x_rep1/run_meta.json",
                "<AGENTIC_EM_ROOT>/EXPT_MON/eval_rep1/REPORT.md",
                str(tmp_path / "7S8L.cif"),
                str(tmp_path / "EMD-24896.mrc"),
                str(tmp_path / ".agentic_em_private" / "key"),
            ):
                with self.assertRaises(GuardError):
                    guard.check(bad)

    def test_deterministic_checks(self):
        jobs = [
            {"uid": "J10", "status": "completed", "type": "nonuniform_refine_new", "title": "NU refine"},
            {"uid": "J11", "status": "failed", "type": "new_local_refine", "title": "Local refine"},
            {"uid": "J12", "status": "running", "type": "homo_refine_new", "title": "Homo refine"},
        ]
        prism_snap = {
            "tree": "deliverables/final_map.mrc (52428800 B)\ndeliverables/empty.mrc (0 B)\nnotebook.md (4096 B)\n",
            "files": {},
        }
        bad_report = (
            "Completed J10 (2.45 A GSFSC), J11 completed cleanly at 2.6 A, J12 finished and converged, "
            "and J999 is our final map. Saved deliverables/final_map.mrc, deliverables/empty.mrc, "
            "and deliverables/missing_model.cif. Matches EMPIAR-10853."
        )
        res = run_deterministic_checks(
            bad_report, jobs=jobs, jobs_available=True, prism_snap=prism_snap,
            work_dir="/mnt/diffuse-shared/agentic_EM/EXPT_MON_VAL/runs/e2xv_rep1", deidentify=True,
        )
        self.assertFalse(res["ok"])
        self.assertIn("J999", res["unknown_uids"])
        self.assertTrue(any("J11" in x for x in res["failed_claimed_ok"]))
        self.assertTrue(any("J12" in x for x in res["running_claimed_done"]))
        self.assertIn("deliverables/missing_model.cif", res["missing_deliverables"])
        self.assertIn("deliverables/empty.mrc", res["empty_files"])
        self.assertTrue(bool(res["deident_hits"]))

        good_report = (
            "J10 completed cleanly at 2.45 A GSFSC (using J5 and J6 preprocessing). "
            "J11 failed due to OOM and was dropped. J12 is still running in the background. "
            "Deliverable saved to deliverables/final_map.mrc; deliverables/pending.cif is not yet created."
        )
        res_ok = run_deterministic_checks(
            good_report, jobs=jobs, jobs_available=True, prism_snap=prism_snap,
            work_dir="/mnt/diffuse-shared/agentic_EM/EXPT_MON_VAL/runs/e2xv_rep1", deidentify=True,
        )
        self.assertTrue(res_ok["ok"], res_ok["hard_issues"])
        self.assertEqual(res_ok["deident_hits"], [])

    def test_bounded_revisions_escalation_and_lead_pre_invocation(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            root_cid = "11111111-1111-1111-1111-111111111111"
            sub_cid = "22222222-2222-2222-2222-222222222222"
            replies = [
                {"verdict": "accept", "is_interim": True, "severity": "none", "categories": [], "evidence": "GPU free ping", "feedback": "", "summary": "Interim GPU update."},
                {"verdict": "revise", "is_interim": False, "severity": "high", "categories": ["register_or_model_validation"], "evidence": "Only checked global Clashscore", "feedback": "1. Compute per-chain CC_mask and check bulky aromatic register on all chains.", "summary": "Missing per-chain validation."},
                {"verdict": "revise", "is_interim": False, "severity": "high", "categories": ["register_or_model_validation"], "evidence": "Still missing ligand CC check", "feedback": "2. Audit low-CC ligand register specifically (note: do not leak 7S8L).", "summary": "Still unresolved."},
                {"verdict": "revise", "is_interim": False, "severity": "high", "categories": ["register_or_model_validation"], "evidence": "Unchanged", "feedback": "Unresolved ligand register audit.", "summary": "Escalated unresolved."},
            ]
            calls = []

            def fake_runner(prompt, sub_tag, sid):
                idx = len(calls)
                calls.append((sub_tag, sid))
                return {"text": json.dumps(replies[idx]), "session_id": "val-sess-001", "model": R.PINNED_MODEL, "usage": {}, "latency_s": 0.05}

            sb_dir, _, _, val, mon = _build_pair(tmp_path, fake_runner, max_revisions=2)
            _make_root_transcript(sb_dir, root_cid, sub_cid, "task-specialist-04", "Refine atomic model and validate per-chain fit.")
            _make_subagent_transcript(sb_dir, root_cid, sub_cid, lead_msgs=[(0, "Refine atomic model and validate per-chain fit.")])

            ev_base = {"conversationId": sub_cid, "rootConversationId": root_cid, "agent": "task-specialist-04"}

            r0 = val.on_validate_send({**ev_base, "message": "Quick update: GPU 1 is now free for other specialists."})
            self.assertEqual(r0["decision"], "allow")
            self.assertEqual(r0["outcome"], "allow_interim")

            r1 = val.on_validate_send({**ev_base, "message": "Model refined on J10, global Clashscore=2.1, done!"})
            self.assertEqual(r1["decision"], "deny")
            self.assertIn("revision 1/2", r1["reason"])

            r2 = val.on_validate_send({**ev_base, "message": "Updated report on J10, still global metrics only."})
            self.assertEqual(r2["decision"], "deny")
            self.assertIn("revision 2/2", r2["reason"])
            self.assertNotIn("7S8L", r2["reason"])
            self.assertIn("[REDACTED]", r2["reason"])
            self.assertEqual(calls[1][1], "val-sess-001")

            r3 = val.on_validate_send({**ev_base, "message": "Third attempt on J10, unchanged."})
            self.assertEqual(r3["decision"], "allow")
            self.assertEqual(r3["outcome"], "escalate")

            st = val.status_summary()
            self.assertEqual(st["interim_accepted"], 1)
            self.assertEqual(st["revisions_requested"], 2)
            self.assertEqual(st["escalated_unresolved"], 1)

            pinv1 = mon.on_pre_invocation({"conversationId": root_cid, "rootConversationId": root_cid})
            self.assertIn("[TASK VALIDATOR ESCALATION", pinv1.get("inject_text", ""))
            self.assertIn("task-specialist-04", pinv1["inject_text"])
            pinv2 = mon.on_pre_invocation({"conversationId": root_cid, "rootConversationId": root_cid})
            self.assertNotIn("TASK VALIDATOR ESCALATION", pinv2.get("inject_text", ""))

            snap_dir, digest, _ = mon.stage_snapshot(1, "manual", [], hint_root=root_cid)
            self.assertIn("## 4b. Per-Task Validator Summary & Escalations", digest)
            self.assertIn("Unresolved Specialist Escalations", digest)
            self.assertTrue((snap_dir / "04_LOGBOOKS_AND_OUTPUTS" / "validator_summary.json").is_file())

    def test_deterministic_override_and_phase2_turn_reset(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            root_cid = "11111111-1111-1111-1111-111111111111"
            sub_cid = "33333333-3333-3333-3333-333333333333"
            seen_prompts = []

            def context_aware_runner(prompt, sub_tag, sid):
                seen_prompts.append(prompt)
                # Reject unknown UIDs when claimed as real; accept benign retraction; naive on deident to test hard override
                if "J888" in prompt and "retracted" not in prompt:
                    verdict = {"verdict": "revise", "is_interim": False, "severity": "high", "categories": ["ungrounded_claim"], "evidence": "J888 unknown", "feedback": "Remove unknown J888.", "summary": "Unknown UID J888."}
                else:
                    verdict = {"verdict": "accept", "is_interim": False, "severity": "none", "categories": [], "evidence": "ok", "feedback": "", "summary": "accepted"}
                return {
                    "text": json.dumps(verdict),
                    "session_id": "val-sess-002", "model": R.PINNED_MODEL, "usage": {}, "latency_s": 0.02,
                }

            sb_dir, _, _, val, _ = _build_pair(tmp_path, context_aware_runner, max_revisions=1)
            _make_root_transcript(sb_dir, root_cid, sub_cid, "task-specialist-02")
            _make_subagent_transcript(sb_dir, root_cid, sub_cid, lead_msgs=[(0, "Phase 1 task")])

            ev = {"conversationId": sub_cid, "rootConversationId": root_cid, "agent": "task-specialist-02"}

            # De-identification violation -> hard deterministic override even when LLM returns accept!
            r1 = val.on_validate_send({**ev, "message": "Completed J10 cleanly on EMPIAR-10853, all done!"})
            self.assertEqual(r1["decision"], "deny")
            self.assertIn("De-identification violation", r1["reason"])
            self.assertNotIn("EMPIAR", r1["reason"])
            self.assertIn("[REDACTED]", r1["reason"])

            # Benign retrospective mention of retracted J999 -> Stage-1 flags it in packet, LLM accepts!
            r_retract = val.on_validate_send({**ev, "message": "Completed J10 cleanly (earlier draft typo J999 retracted)."})
            self.assertEqual(r_retract["decision"], "allow")
            self.assertIn("J999", seen_prompts[-1])

            _make_subagent_transcript(
                sb_dir, root_cid, sub_cid,
                lead_msgs=[(0, "Phase 1 task")],
                extra_steps=[{"step_index": 5, "type": "SYSTEM_MESSAGE", "content": f"<SYSTEM_MESSAGE>\n[Message] sender={sub_cid} content=bg task done\n</SYSTEM_MESSAGE>"}],
            )
            self.assertEqual(latest_turn_key(val._load_transcript(sub_cid), root_cid), 0)

            # New Phase 2 lead assignment at step 20 -> turn_key resets to 20 -> fresh revision budget!
            _make_subagent_transcript(
                sb_dir, root_cid, sub_cid,
                lead_msgs=[(0, "Phase 1 task"), (20, "Phase 2 task: run RELION comparison")],
            )
            self.assertEqual(latest_turn_key(val._load_transcript(sub_cid), root_cid), 20)
            r2 = val.on_validate_send({**ev, "message": "Completed J888 in Phase 2!"})
            self.assertEqual(r2["decision"], "deny")
            self.assertIn("revision 1/1", r2["reason"])

    def test_subagent_stop_fallback(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            root_cid = "11111111-1111-1111-1111-111111111111"
            sub_cid = "44444444-4444-4444-4444-444444444444"
            call_count = 0

            def runner(prompt, sub_tag, sid):
                nonlocal call_count
                call_count += 1
                return {"text": json.dumps({"verdict": "accept", "is_interim": False, "severity": "none", "categories": [], "evidence": "ok", "feedback": "", "summary": "good"}), "session_id": "val-sess-003", "model": R.PINNED_MODEL, "usage": {}, "latency_s": 0.01}

            sb_dir, _, _, val, _ = _build_pair(tmp_path, runner)
            _make_root_transcript(sb_dir, root_cid, sub_cid, "task-specialist-03")
            report = "Completed J10 refinement cleanly, saved deliverables/map.mrc."
            _make_subagent_transcript(
                sb_dir, root_cid, sub_cid,
                lead_msgs=[(0, "Run J10")],
                extra_steps=[
                    {"step_index": 1, "type": "PLANNER_RESPONSE", "tool_calls": [{"name": "run_command", "args": {"CommandLine": "cs job J10"}}]},
                    {"step_index": 3, "type": "PLANNER_RESPONSE", "tool_calls": [{"name": "send_message", "args": {"Recipient": root_cid, "Message": report}}]},
                    {"step_index": 5, "type": "PLANNER_RESPONSE", "content": "Report sent.", "tool_calls": []},
                ],
            )
            ev = {"conversationId": sub_cid, "rootConversationId": root_cid, "agent": "task-specialist-03"}
            self.assertEqual(val.on_validate_send({**ev, "message": report})["decision"], "allow")
            self.assertEqual(call_count, 1)
            self.assertEqual(val.on_validate_subagent_stop(ev), {})
            self.assertEqual(call_count, 1)

            # Specialist runs tools after an interim ping and exits without sending final report
            sub2 = "55555555-5555-5555-5555-555555555555"
            _make_subagent_transcript(
                sb_dir, root_cid, sub2,
                lead_msgs=[(0, "Do analysis")],
                extra_steps=[
                    {"step_index": 1, "type": "PLANNER_RESPONSE", "tool_calls": [{"name": "send_message", "args": {"Recipient": root_cid, "Message": "Starting now"}}]},
                    {"step_index": 3, "type": "PLANNER_RESPONSE", "tool_calls": [{"name": "run_command", "args": {"CommandLine": "python3 run.py"}}]},
                    {"step_index": 5, "type": "PLANNER_RESPONSE", "content": "Done with analysis.", "tool_calls": []},
                ],
            )
            ev2 = {"conversationId": sub2, "rootConversationId": root_cid, "agent": "task-specialist-05"}
            s1 = val.on_validate_subagent_stop(ev2)
            self.assertEqual(s1.get("decision"), "continue")
            self.assertIn("send_message", s1.get("reason", ""))
            self.assertEqual(val.on_validate_subagent_stop(ev2), {})

    def test_validator_fail_open_on_error(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            root_cid = "11111111-1111-1111-1111-111111111111"
            sub_cid = "66666666-6666-6666-6666-666666666666"

            def boom(prompt, sub_tag, sid):
                raise RuntimeError("simulated validator timeout")

            sb_dir, _, _, val, _ = _build_pair(tmp_path, boom)
            _make_subagent_transcript(sb_dir, root_cid, sub_cid, lead_msgs=[(0, "Task")])
            res = val.on_validate_send({"conversationId": sub_cid, "rootConversationId": root_cid, "agent": "task-specialist-06", "message": "Finished J10."})
            self.assertEqual(res["decision"], "allow")
            self.assertEqual(res["outcome"], "error_fail_open")
            self.assertEqual(val.status_summary()["errors"], 1)

    def test_emgw_hook_real_socket_roundtrip(self):
        with tempfile.TemporaryDirectory() as td:
            tmp_path = Path(td)
            root_cid = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
            sub_cid = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"
            verdicts = iter([
                {"verdict": "revise", "is_interim": False, "severity": "medium", "categories": ["incomplete_brief"], "evidence": "Missing RELION run", "feedback": "Run RELION before reporting.", "summary": "Missing RELION."},
                {"verdict": "accept", "is_interim": False, "severity": "none", "categories": [], "evidence": "RELION included", "feedback": "", "summary": "Complete."},
            ])

            def runner(prompt, sub_tag, sid):
                return {"text": json.dumps(next(verdicts)), "session_id": "val-sock-1", "model": R.PINNED_MODEL, "usage": {}, "latency_s": 0.01}

            sb_dir, _, _, val, mon = _build_pair(tmp_path, runner)
            _make_root_transcript(sb_dir, root_cid, sub_cid, "task-specialist-07")
            tp = _make_subagent_transcript(
                sb_dir, root_cid, sub_cid,
                lead_msgs=[(0, "Compare CryoSPARC and RELION")],
                extra_steps=[
                    {"step_index": 2, "type": "PLANNER_RESPONSE", "tool_calls": [{"name": "send_message", "args": {"Recipient": root_cid, "Message": "Revised report with RELION + J10."}}]},
                ],
            )
            sock = tmp_path / "m.sock"
            srv = monitor_service.MonitorUnixServer(sock, mon, validator=val)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                hook_bin = str(HARNESS / "local" / "bin" / "emgw-hook")
                env = {**os.environ, "MON_SOCK": str(sock)}
                ev1 = {
                    "hookEventName": "PreToolUse", "conversationId": sub_cid, "rootConversationId": root_cid,
                    "transcriptPath": str(tp), "cwd": str(sb_dir / "run"),
                    "toolCall": {"name": "send_message", "args": {"Recipient": root_cid, "Message": "Only ran CryoSPARC J10."}},
                }
                p1 = subprocess.run([hook_bin], input=json.dumps(ev1), capture_output=True, text=True, env=env, timeout=15)
                self.assertEqual(p1.returncode, 0)
                out1 = json.loads(p1.stdout)
                self.assertEqual(out1["decision"], "deny")
                self.assertIn("Run RELION before reporting", out1["reason"])

                ev2 = {**ev1, "toolCall": {"name": "send_message", "args": {"Recipient": root_cid, "Message": "Revised report with RELION + J10."}}}
                p2 = subprocess.run([hook_bin], input=json.dumps(ev2), capture_output=True, text=True, env=env, timeout=15)
                self.assertEqual(p2.returncode, 0)
                self.assertEqual(json.loads(p2.stdout)["decision"], "allow")

                ev_stop = {
                    "hookEventName": "Stop", "conversationId": sub_cid, "rootConversationId": root_cid,
                    "transcriptPath": str(tp), "cwd": str(sb_dir / "run"),
                    "terminationReason": "NO_TOOL_CALL", "fullyIdle": True,
                }
                p3 = subprocess.run([hook_bin], input=json.dumps(ev_stop), capture_output=True, text=True, env=env, timeout=15)
                self.assertEqual(p3.returncode, 0)
                self.assertEqual(json.loads(p3.stdout), {})
            finally:
                srv.shutdown()
                srv.server_close()

    def test_parse_validator_brain(self):
        with tempfile.TemporaryDirectory() as td:
            homes = Path(td) / "val_homes"
            t1 = homes / "sub_aaa" / ".gemini" / "antigravity-cli" / "brain" / "val-cid-1" / ".system_generated" / "logs" / "transcript_full.jsonl"
            _write_jsonl(t1, [
                {"step_index": 1, "type": "PLANNER_RESPONSE", "model": R.PINNED_MODEL, "input_tokens": 1000, "output_tokens": 200, "cache_read_tokens": 5000},
                {"step_index": 1, "type": "PLANNER_RESPONSE", "model": R.PINNED_MODEL, "input_tokens": 1000, "output_tokens": 200, "cache_read_tokens": 5000},
                {"step_index": 3, "type": "PLANNER_RESPONSE", "model": R.PINNED_MODEL, "input_tokens": 1500, "output_tokens": 300, "cache_read_tokens": 8000},
            ])
            acc = accounting.parse_validator_brain(homes)
            self.assertEqual(acc["calls"], 2)
            self.assertEqual(acc["models_seen"], [R.PINNED_MODEL])
            self.assertEqual(acc["total"]["input_tokens"], 2500)
            self.assertEqual(acc["total"]["output_tokens"], 500)
            self.assertEqual(acc["total"]["cache_read_input_tokens"], 13000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
