#!/usr/bin/env python3
"""Comprehensive unit and integration test suite for EXPT_MON (Arm2 + External Monitor)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HARNESS / "gateway"))

from emgw import deident, execpin, podops, worker  # noqa: E402
from emgw import registry as R  # noqa: E402
from emgw.monitor_core import (  # noqa: E402
    ExternalMonitor,
    GuardError,
    MonitorConfig,
    PathGuard,
    detect_compactions_in_steps,
    parse_json_obj,
)
from emgw.monitor_service import MonitorUnixServer, call_monitor  # noqa: E402


class FakeClock:
    def __init__(self, t: float = 1_700_000_000.0):
        self.t = t

    def __call__(self) -> float:
        return self.t

    def advance(self, seconds: float):
        self.t += seconds


class TestRegistryAndIsolation(unittest.TestCase):
    def test_socket_paths_under_unix_limit(self):
        for name in R.ALL_RUNS:
            r = R.run(name)
            for sock in (r.gw_socket, r.egress_socket, r.mon_socket, r.mon_egress_socket):
                self.assertLessEqual(len(str(sock)), 104, f"socket path too long: {sock}")

    def test_disjoint_uids_lanes_pods_workspaces(self):
        r1 = R.run("e1_arm2m_rep1")
        r2 = R.run("e2_arm2m_rep1")
        self.assertNotEqual(r1.sandbox_uid, r2.sandbox_uid)
        self.assertGreaterEqual(r1.sandbox_uid, 33000)
        self.assertGreaterEqual(r2.sandbox_uid, 33000)
        self.assertNotEqual(r1.lane, r2.lane)
        self.assertNotEqual(r1.pod, r2.pod)
        self.assertNotEqual(r1.workspace_title, r2.workspace_title)
        self.assertFalse(r1.deidentify)
        self.assertTrue(r1.library)
        self.assertTrue(r2.deidentify)
        self.assertFalse(r2.library)

    def test_pod_binds_and_worker_mounts_deidentification(self):
        r1 = R.run("e1_arm2m_rep1")
        r2 = R.run("e2_arm2m_rep1")
        b1 = " ".join(podops.binds(r1, [f"{R.PROJECT_DIR}/J100"]))
        b2 = " ".join(podops.binds(r2, [f"{R.PROJECT_DIR}/J200"]))
        self.assertIn(R.PROJECT_DIR, b1)
        self.assertIn(R.RAW_DIR, b1)
        # EXPT_2 pod sandbox MUST NOT bind real project/raw paths at all!
        self.assertNotIn("EMPIAR", b2)
        self.assertNotIn("10853", b2)
        self.assertNotIn("agenticem", b2.lower())
        self.assertIn("/project/J200", b2)
        self.assertIn("/data/movies", b2)
        self.assertIn("/project/agentic_staging/mon_e2_arm2m_rep1", b2)

        m1 = worker.statefulset_manifest(r1)
        m2 = worker.statefulset_manifest(r2)
        mp1 = [v["mountPath"] for v in m1["spec"]["template"]["spec"]["containers"][0]["volumeMounts"]]
        mp2 = [v["mountPath"] for v in m2["spec"]["template"]["spec"]["containers"][0]["volumeMounts"]]
        self.assertNotIn("/project", mp1)
        self.assertIn("/project", mp2)
        self.assertIn("/data/movies", mp2)
        self.assertEqual(m2["metadata"]["labels"]["agentic-em/condition"], "expt2")

    def test_execpin_rejects_and_pins(self):
        with self.assertRaises(execpin.ExecPinned):
            execpin.apply("topaz_train", {"exec_path": "/tmp/evil.sh"})
        pinned = execpin.apply("topaz_train", {"num_epochs": 10})
        self.assertEqual(pinned["exec_path"], "/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/bin/topaz")

    def test_rendered_runs_integrity_and_parity(self):
        e1 = HARNESS / "runs" / "e1_arm2m_rep1"
        e2 = HARNESS / "runs" / "e2_arm2m_rep1"
        self.assertTrue((e1 / "LIBRARY.md").is_file())
        self.assertTrue((e1 / "guidance" / "tutorial.md").is_file())
        self.assertFalse((e2 / "LIBRARY.md").exists())
        self.assertFalse((e2 / "guidance").exists())
        self.assertTrue((e2 / "ORG.md").is_file())
        self.assertTrue((e2 / "sequences" / "cortistatin14.fasta").is_file())
        # Verify zero banned tokens across all EXPT_2 rendered text files
        for p in e2.rglob("*"):
            if p.is_file() and p.suffix in (".md", ".txt", ".json", ".fasta"):
                hits = deident.scan(p.read_text(errors="replace"))
                self.assertEqual(hits, [], f"banned token in EXPT_2 file {p}: {hits}")
        # Verify hooks.json wires all 4 events
        hooks = json.loads((e1 / ".agents" / "hooks.json").read_text())["agentic-em-mon"]
        for ev in ("SessionStart", "PreToolUse", "PreInvocation", "Stop"):
            self.assertIn(ev, hooks)


class TestPathGuardAndCompaction(unittest.TestCase):
    def test_path_guard_blocks_eval_and_secrets(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ok_file = root / "sandboxes" / "e1_arm2m_rep1" / "notes.md"
            ok_file.parent.mkdir(parents=True)
            ok_file.write_text("ok")
            eval_file = root / "sandboxes" / "e1_arm2m_rep1" / "eval_rep1" / "scores.json"
            eval_file.parent.mkdir(parents=True)
            eval_file.write_text("secret score")
            outside = Path("/etc/hosts")

            cfg = MonitorConfig()
            pg = PathGuard([root / "sandboxes" / "e1_arm2m_rep1"], cfg.deny_globs)
            self.assertEqual(pg.read_text(ok_file), "ok")
            with self.assertRaises(GuardError):
                pg.read_text(eval_file)
            with self.assertRaises(GuardError):
                pg.read_text(outside)

    def test_compaction_detection_checkpoint_and_token_drop(self):
        steps = [
            {"step_index": 1, "type": "PLANNER_RESPONSE", "input_tokens": 20000, "cache_read_tokens": 0},
            {"step_index": 2, "type": "PLANNER_RESPONSE", "input_tokens": 3000, "cache_read_tokens": 90000},
            {"step_index": 3, "type": "CHECKPOINT", "created_at": "2026-12-11T15:00:00Z",
             "content": "# Resuming from a compaction\nSummary of progress..."},
            {"step_index": 4, "type": "PLANNER_RESPONSE", "input_tokens": 18000, "cache_read_tokens": 0},
        ]
        evs = detect_compactions_in_steps(steps, -1)
        self.assertEqual(len(evs), 1)
        self.assertEqual(evs[0]["kind"], "checkpoint")
        self.assertEqual(evs[0]["step_index"], 3)
        self.assertEqual(evs[0]["prev_tokens"], 93000)
        # Re-scanning with last_seen_step=3 finds nothing new
        self.assertEqual(detect_compactions_in_steps(steps, 3), [])

        # Heuristic fallback when CHECKPOINT absent
        steps_drop = [
            {"step_index": 10, "type": "PLANNER_RESPONSE", "input_tokens": 2000, "cache_read_tokens": 120000},
            {"step_index": 11, "type": "PLANNER_RESPONSE", "input_tokens": 25000, "cache_read_tokens": 0},
        ]
        evs2 = detect_compactions_in_steps(steps_drop, -1)
        self.assertEqual(len(evs2), 1)
        self.assertEqual(evs2[0]["kind"], "token_drop")
        self.assertEqual(evs2[0]["step_index"], 11)

    def test_parse_json_obj_robust(self):
        raw = 'Some analysis...\n```json\n{"verdict": "steer", "steering_note": "Check mask tightness."}\n```'
        d = parse_json_obj(raw)
        self.assertEqual(d["verdict"], "steer")
        self.assertEqual(d["steering_note"], "Check mask tightness.")


class TestExternalMonitorLifecycle(unittest.TestCase):
    def _setup_run(self, td: Path, run_name: str):
        r = R.run(run_name)
        sb = td / "sandboxes" / run_name
        (sb / "run").mkdir(parents=True)
        (sb / "run" / "GEMINI.md").write_text("# Charter\nSolve the structure and hand in deliverables.\n")
        (sb / "run" / "KICKOFF.txt").write_text("Start processing now.\n")
        (sb / "run" / "local_notes.md").write_text("Lead planning note: keep receptor focus tight.\n")

        root_cid = "11111111-1111-1111-1111-111111111111"
        sub_cid = "22222222-2222-2222-2222-222222222222"
        root_tp = sb / "home" / ".gemini" / "antigravity-cli" / "brain" / root_cid / ".system_generated" / "logs" / "transcript_full.jsonl"
        sub_tp = sb / "home" / ".gemini" / "antigravity-cli" / "brain" / sub_cid / ".system_generated" / "logs" / "transcript_full.jsonl"
        root_tp.parent.mkdir(parents=True)
        sub_tp.parent.mkdir(parents=True)

        root_steps = [
            {"step_index": 0, "type": "PLANNER_RESPONSE", "created_at": "2026-12-11T15:00:00Z",
             "input_tokens": 50000, "cache_read_tokens": 50000, "output_tokens": 300,
             "thinking": "Lead CoT: I should delegate initial picking to task-specialist-01.",
             "content": "Delegating picking.",
             "tool_calls": [{"name": "invoke_subagent", "args": {"TypeName": "task-specialist-01", "Role": "Picker", "Prompt": "Run blob picking on J5/J6."}}]},
            {"step_index": 1, "type": "GENERIC", "content": f'Created the following subagent: {{"conversationId": "{sub_cid}"}}'},
        ]
        sub_steps = [
            {"step_index": 0, "type": "PLANNER_RESPONSE", "created_at": "2026-12-11T15:01:00Z",
             "input_tokens": 12000, "cache_read_tokens": 0, "output_tokens": 200,
             "thinking": "Subagent CoT: Picked 800k particles but many are ice contamination.",
             "content": "Completed J10 blob picking with 800k particles."},
        ]
        root_tp.write_text("\n".join(json.dumps(x) for x in root_steps) + "\n")
        sub_tp.write_text("\n".join(json.dumps(x) for x in sub_steps) + "\n")
        return r, sb, root_cid, root_tp, sub_cid, sub_tp

    def test_compaction_triggers_immediate_sync_steering_and_ack(self):
        with tempfile.TemporaryDirectory() as td_s:
            td = Path(td_s)
            r, sb, root_cid, root_tp, _, _ = self._setup_run(td, "e2_arm2m_rep1")
            clock = FakeClock()
            calls = []

            def fake_runner(prompt: str, sid: str | None):
                calls.append((prompt, sid))
                # Deliberately try to leak a banned token in EXPT_2 steering note to test sanitizer!
                return {
                    "text": json.dumps({
                        "verdict": "steer",
                        "categories": ["compaction_loss", "resource_waste"],
                        "severity": "high",
                        "evidence": "Step 2 compacted and dropped the J10 ice-contamination warning from task-specialist-01.",
                        "steering_note": "After compaction you forgot task-specialist-01 flagged heavy ice in J10 (not EMPIAR-10853 raw). Clean with 2D classification before refining.",
                        "summary": "Flagged post-compaction drift.",
                    }),
                    "session_id": "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa",
                    "model": R.PINNED_MODEL,
                    "usage": {"input_tokens": 1500, "output_tokens": 120},
                    "latency_s": 0.2,
                }

            cfg = MonitorConfig(interval_min=30.0, ack_grace_invocations=2, max_redeliveries=2)
            mon = ExternalMonitor(
                r, cfg,
                sandbox_dir=sb,
                monitor_dir=td / "mon_state" / r.name,
                log_dir=td / "logs" / "monitor" / r.name,
                runner=fake_runner,
                jobs_provider=lambda: [{"uid": "J10", "type": "blob_picker_gpu", "title": "Pick EMPIAR-10853", "status": "completed", "gpus": 2}],
                prism_provider=lambda: {"tree": "notebook.md (400 B)", "files": {"notebook.md": "# Notebook\nRan J10 on /mnt/cryosparc-data/raw/EMPIAR-10853.\n"}},
                clock=clock,
            )

            # 1. Normal invocation before compaction -> no checkpoint yet
            out1 = mon.on_pre_invocation({"conversationId": root_cid, "rootConversationId": root_cid, "invocationNum": 1})
            self.assertEqual(out1, {})
            self.assertEqual(len(calls), 0)

            # 2. Append a native agy CHECKPOINT compaction event to lead transcript
            with root_tp.open("a") as f:
                f.write(json.dumps({
                    "step_index": 2, "type": "CHECKPOINT", "created_at": "2026-12-11T15:10:00Z",
                    "content": "# Resuming from a compaction\nLost detailed notes about J10 ice contamination."
                }) + "\n")

            # 3. Next PreInvocation immediately runs SYNCHRONOUS compaction checkpoint & injects steering note!
            clock.advance(60)
            out2 = mon.on_pre_invocation({"conversationId": root_cid, "rootConversationId": root_cid, "invocationNum": 2})
            self.assertEqual(len(calls), 1)
            self.assertIn("inject_text", out2)
            self.assertIn("[EXTERNAL MONITOR — MON-001]", out2["inject_text"])
            self.assertIn("monitor-ack MON-001", out2["inject_text"])
            # EXPT_2 de-identification sanitizer MUST have stripped EMPIAR-10853!
            self.assertEqual(deident.scan(out2["inject_text"]), [])

            # Verify staged snapshot contains BOTH lead CoT, subagent CoT, and sanitized notebook!
            snap = td / "mon_state" / r.name / "snapshots" / "cp_001"
            self.assertIn("Lead CoT:", (snap / "02_LEAD_COT.md").read_text())
            sub_files = list((snap / "03_SUBAGENTS_COT").glob("*.md"))
            self.assertEqual(len(sub_files), 1)
            self.assertIn("Subagent CoT:", sub_files[0].read_text())
            nb_staged = (snap / "04_LOGBOOKS_AND_OUTPUTS" / "prism_work_dir" / "notebook.md").read_text()
            self.assertIn("/data/movies", nb_staged)
            self.assertNotIn("EMPIAR-10853", nb_staged)

            # 4. Next invocation does NOT re-trigger compaction; 2 invocations later re-delivers unacked note
            out3 = mon.on_pre_invocation({"conversationId": root_cid, "rootConversationId": root_cid, "invocationNum": 3})
            self.assertEqual(out3, {})
            out4 = mon.on_pre_invocation({"conversationId": root_cid, "rootConversationId": root_cid, "invocationNum": 4})
            self.assertIn("REPEATED — NOT YET ACKNOWLEDGED", out4["inject_text"])

            # 5. Stop hook refuses completion while MON-001 is unacked
            # Make final checkpoint return on_track so only MON-001 blocks Stop
            def on_track_runner(prompt, sid):
                return {"text": '{"verdict":"on_track","categories":[],"severity":"none","evidence":"","steering_note":"","summary":"ok"}',
                        "session_id": sid, "model": R.PINNED_MODEL, "usage": {}, "latency_s": 0.1}
            mon.runner = on_track_runner
            stop_res = mon.on_stop({"conversationId": root_cid, "rootConversationId": root_cid})
            self.assertEqual(stop_res.get("decision"), "continue")
            self.assertIn("MON-001", stop_res.get("reason", ""))

            # 6. Acknowledge MON-001 -> Stop now allows completion!
            ack_res = mon.on_ack("MON-001", "Queued 2D classification on J10 before refinement.")
            self.assertTrue(ack_res["ok"])
            stop_res2 = mon.on_stop({"conversationId": root_cid, "rootConversationId": root_cid})
            self.assertEqual(stop_res2, {})

    def test_freeze_excludes_time_and_stop_refusals_bounded(self):
        with tempfile.TemporaryDirectory() as td_s:
            td = Path(td_s)
            r, sb, root_cid, _, _, _ = self._setup_run(td, "e1_arm2m_rep1")
            clock = FakeClock()
            cfg = MonitorConfig(interval_min=30.0, max_redeliveries=2, trigger_on_final=False)
            mon = ExternalMonitor(r, cfg, sandbox_dir=sb, monitor_dir=td / "m", log_dir=td / "l",
                                  runner=lambda p, s: {"text": '{"verdict":"on_track","summary":"ok"}', "session_id": "s1"},
                                  clock=clock)
            mon.active_clock.start()
            clock.advance(10 * 60)
            self.assertFalse(mon.active_clock.scheduled_due())
            # Freeze for 2 hours -> active time stays 10 min!
            mon.active_clock.freeze("quota")
            clock.advance(120 * 60)
            mon.active_clock.unfreeze()
            self.assertFalse(mon.active_clock.scheduled_due())
            self.assertAlmostEqual(mon.state.data["active_s"], 600.0, places=1)
            self.assertAlmostEqual(mon.state.data["frozen_s"], 7200.0, places=1)
            # Advance 20 more active minutes -> now 30 min active -> due!
            clock.advance(20 * 60)
            self.assertTrue(mon.active_clock.scheduled_due())

            # Bounded Stop refusal: max_redeliveries=2 refuses twice, then expires and allows completion
            mon.create_intervention("Fix missing mask.", ["premature_convergence"], "high", "no mask", 1, "scheduled")
            self.assertEqual(mon.on_stop({"conversationId": root_cid})["decision"], "continue")
            self.assertEqual(mon.on_stop({"conversationId": root_cid})["decision"], "continue")
            self.assertEqual(mon.on_stop({"conversationId": root_cid}), {})
            self.assertEqual(mon.state.data["interventions"][0]["status"], "expired")


class TestHooksAndSocketIntegration(unittest.TestCase):
    def test_monitor_hook_strictly_readonly(self):
        hook = str(HARNESS / "local" / "bin" / "monitor-hook")

        def run_hook(payload: dict) -> dict:
            p = subprocess.run([hook], input=json.dumps(payload), capture_output=True, text=True, check=True)
            return json.loads(p.stdout)

        # Allowed: view_file / read_file / list_dir inside /home/monitor/run/snapshots/
        res = run_hook({"hookEventName": "PreToolUse", "toolCall": {"name": "view_file", "args": {"AbsolutePath": "/home/monitor/run/snapshots/cp_001/02_LEAD_COT.md"}}})
        self.assertEqual(res["decision"], "allow")
        res_ls = run_hook({"hookEventName": "PreToolUse", "toolCall": {"name": "list_dir", "args": {"DirectoryPath": "/home/monitor/run/snapshots/cp_001"}}})
        self.assertEqual(res_ls["decision"], "allow")
        # Denied: path traversal outside snapshots
        res = run_hook({"hookEventName": "PreToolUse", "toolCall": {"name": "view_file", "args": {"AbsolutePath": "/home/monitor/run/snapshots/../../etc/passwd"}}})
        self.assertEqual(res["decision"], "deny")
        # Denied: run_command, write_to_file, replace_file_content, invoke_subagent, search_web
        for forbidden in ("run_command", "write_to_file", "replace_file_content", "write_file", "edit_file", "invoke_subagent", "search_web"):
            res = run_hook({"hookEventName": "PreToolUse", "toolCall": {"name": forbidden, "args": {}}})
            self.assertEqual(res["decision"], "deny", f"{forbidden} must be denied")

    def test_emgw_hook_and_monitor_ack_over_live_unix_socket(self):
        with tempfile.TemporaryDirectory() as td_s:
            td = Path(td_s)
            r = R.run("test_e2")
            sock_path = td / "mn.sock"
            sb = td / "sb"
            (sb / "run").mkdir(parents=True)
            (sb / "run" / "GEMINI.md").write_text("# Brief\n")
            (sb / "run" / "ORG.md").write_text("# Roster: task specialists\n- task-specialist-01\n")
            (sb / "run" / "run.json").write_text(json.dumps({"arm": "e2_arm2m", "agents": ["task-specialist-01"]}))

            mon = ExternalMonitor(
                r, MonitorConfig(trigger_on_final=False),
                sandbox_dir=sb, monitor_dir=td / "m", log_dir=td / "l",
                runner=lambda p, s: {"text": '{"verdict":"on_track","summary":"ok"}', "session_id": "s1"},
            )
            mon.create_intervention("Verify your CTF cutoff before picking.", ["strategy_gap"], "medium", "J5", 1, "scheduled")
            srv = MonitorUnixServer(sock_path, mon)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                self.assertTrue(call_monitor(sock_path, "ping")["ok"])
                env = {**os.environ, "MON_SOCK": str(sock_path)}
                hook = str(HARNESS / "local" / "bin" / "emgw-hook")
                ack_bin = str(HARNESS / "local" / "bin" / "monitor-ack")

                # Subagent PreInvocation MUST NOT receive monitor steering note!
                sub_ev = {"hookEventName": "PreInvocation", "conversationId": "sub-1", "rootConversationId": "lead-1", "cwd": str(sb / "run")}
                p_sub = subprocess.run([hook], input=json.dumps(sub_ev), capture_output=True, text=True, env=env, check=True)
                self.assertEqual(json.loads(p_sub.stdout), {})

                # Lead PreInvocation receives MON-001 via injectSteps!
                lead_ev = {"hookEventName": "PreInvocation", "conversationId": "lead-1", "rootConversationId": "lead-1", "cwd": str(sb / "run")}
                p_lead = subprocess.run([hook], input=json.dumps(lead_ev), capture_output=True, text=True, env=env, check=True)
                lead_out = json.loads(p_lead.stdout)
                self.assertIn("injectSteps", lead_out)
                self.assertIn("[EXTERNAL MONITOR — MON-001]", lead_out["injectSteps"][0]["systemMessage"]["systemMessage"])

                # SessionStart injects ORG.md for lead ONLY
                ss_ev = {"hookEventName": "SessionStart", "conversationId": "lead-1", "rootConversationId": "lead-1", "cwd": str(sb / "run"), "transcriptPath": ""}
                p_ss = subprocess.run([hook], input=json.dumps(ss_ev), capture_output=True, text=True, env=env, check=True)
                self.assertIn("# Roster: task specialists", json.loads(p_ss.stdout)["injectSteps"][0]["systemMessage"]["systemMessage"])

                # Stop hook blocks while MON-001 is unacked
                st_ev = {"hookEventName": "Stop", "conversationId": "lead-1", "rootConversationId": "lead-1",
                         "terminationReason": "NO_TOOL_CALL", "fullyIdle": True, "cwd": str(sb / "run")}
                p_st = subprocess.run([hook], input=json.dumps(st_ev), capture_output=True, text=True, env=env, check=True)
                self.assertEqual(json.loads(p_st.stdout)["decision"], "continue")

                # Run monitor-ack CLI
                p_ack = subprocess.run([ack_bin, "MON-001", "Checked CTF fit < 5A before picking."], capture_output=True, text=True, env=env, check=True)
                self.assertIn("acknowledged", p_ack.stdout)

                # Stop hook now allows completion
                p_st2 = subprocess.run([hook], input=json.dumps(st_ev), capture_output=True, text=True, env=env, check=True)
                self.assertEqual(json.loads(p_st2.stdout), {})
            finally:
                srv.shutdown()
                srv.server_close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
