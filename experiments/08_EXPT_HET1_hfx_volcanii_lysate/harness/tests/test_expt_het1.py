"""Unit & integration test suite for EXPT_HET1 harness (registry, deident, media guard, PathGuard, validator, k8s)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HARNESS / "gateway"))

from emgw import deident, podops, worker  # noqa: E402
from emgw import registry as R  # noqa: E402
from emgw.monitor_core import ExternalMonitor, GuardError, MonitorConfig  # noqa: E402
from emgw.validator_core import TaskValidator, ValidatorConfig  # noqa: E402


def test_registry_and_sockets():
    assert R.PROJECT_UID == "P6"
    assert R.PREPROC_WS == "W1"
    assert R.PREPROC_WS_TITLE == "initial_processing"
    assert R.PREPROC_JOBS == ["J1", "J2", "J3"]
    assert R.PINNED_MODEL == "gemini-4-neon-xhigh"
    assert R.MONITOR_MODEL == "gemini-4-neon-xhigh"
    assert R.VALIDATOR_MODEL == "gemini-4-neon-high"

    fc = R.run("het1_fc_rep1")
    nc = R.run("het1_nc_rep1")
    fc2 = R.run("het1_fc_rep2")
    nc2 = R.run("het1_nc_rep2")
    assert fc.condition == "full_context" and fc.library and not fc.deidentify and fc.pod_key == "h1fc" and fc.lane == "h1_fc"
    assert nc.condition == "no_context" and not nc.library and nc.deidentify and nc.pod_key == "h1nc" and nc.lane == "h1_nc"
    assert fc2.condition == "full_context" and fc2.pod_key == "h1fc2" and fc2.lane == "h1_fc2" and fc2.sandbox_uid == 36102
    assert nc2.condition == "no_context" and nc2.pod_key == "h1nc2" and nc2.lane == "h1_nc2" and nc2.sandbox_uid == 36202
    assert fc.sandbox_uid == 36101 and nc.sandbox_uid == 36201

    for name in R.ALL_RUNS:
        r = R.run(name)
        for sock in (r.gw_socket, r.egress_socket, r.mon_socket, r.mon_dir_socket, r.mon_egress_socket, r.val_egress_socket):
            assert len(str(sock)) <= 100, f"socket too long ({len(str(sock))} B): {sock}"


def test_deident_and_epu_timestamps():
    raw_proj = "/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-dataset-2/J2/motioncorrected/x.mrc"
    assert deident.outbound(raw_proj) == "/project/J2/motioncorrected/x.mrc"
    assert deident.inbound("/project/J2/motioncorrected/x.mrc") == raw_proj
    assert deident.outbound("/mnt/cryosparc-data/raw/dataset_2/gain_ref.mrc") == "/data/movies/gain_ref.mrc"
    assert deident.inbound("/data/movies/gain_ref.mrc") == "/mnt/cryosparc-data/raw/dataset_2/gain_ref.mrc"
    assert deident.outbound("AgenticEM - Dataset 2") == "DATASET_2"

    # Standard EPU timestamp 20240917 must NOT false-positive, whereas session code 240917 MUST be caught
    assert deident.scan("FoilHole_20124848_Data_20151423_20240917_153342_fractions.tiff") == []
    assert deident.scan("Hfx_volcanii_240917_Krios") != []
    assert deident.scan("Souza et al. EMD-76336 AMPKγ-HPF cryoPRISM") != []
    assert deident.scan_template("Search for 70S ribosomes, thermosome, HVO_2384, and hibernating states") != []
    assert set(deident.scan_template("HVO_2384 hibernating")) == {"HVO_2384", "hibernat"}
    assert deident.scan("Discovered 70S ribosomes and HVO_2384 in hibernating state from the lysate data") == []


def test_k8s_worker_and_agent_exec():
    fc_sts = worker.statefulset_manifest(R.run("het1_fc_rep1"))
    nc_sts = worker.statefulset_manifest(R.run("het1_nc_rep1"))
    fc_mounts = {m["mountPath"] for m in fc_sts["spec"]["template"]["spec"]["containers"][0]["volumeMounts"]}
    nc_mounts = {m["mountPath"] for m in nc_sts["spec"]["template"]["spec"]["containers"][0]["volumeMounts"]}
    assert R.TOOLS_OVERLAY_DIR in fc_mounts and R.TOOLS_DIR in fc_mounts
    assert R.TOOLS_OVERLAY_DIR in nc_mounts and R.TOOLS_DIR in nc_mounts
    assert "/project" in nc_mounts and "/data/movies" in nc_mounts
    assert "/project" not in fc_mounts

    ae = (HARNESS / "k8s" / "pod-scripts" / "agent-exec").read_text()
    assert 'HOST_HYPHEN="pod-${RUN//_/-}"' in ae
    assert "EXPT_HET1/tools/bin:/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/bin" in ae

    nc_binds = podops.binds(R.run("het1_nc_rep1"), [])
    assert "/project/J3" in nc_binds and "/data/movies" in nc_binds and R.TOOLS_OVERLAY_DIR in nc_binds


def test_monitor_and_validator_pathguard_isolation():
    cfg = MonitorConfig.load()
    vcfg = ValidatorConfig.load()
    assert cfg.model == "gemini-4-neon-xhigh"
    assert vcfg.model == "gemini-4-neon-high"

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        nc_run = R.run("test_het1_nc")
        mon = ExternalMonitor(nc_run, cfg, sandbox_dir=td_p / "sb", monitor_dir=td_p / "mon", log_dir=td_p / "log")
        val = TaskValidator(nc_run, vcfg, sandbox_dir=td_p / "sb", monitor_dir=td_p / "mon", log_dir=td_p / "log")
        for blocked in (
            HARNESS.parent / "full_context" / "guidance_library" / "units.yaml",
            HARNESS.parent / "Souza2026_AHA_preprint.pdf",
            HARNESS.parent / "eval_rep1" / "REPORT.md",
        ):
            for g in (mon.guard, val.guard):
                try:
                    g.check(blocked)
                    raise AssertionError(f"PathGuard failed to block {blocked}")
                except GuardError:
                    pass


def test_emgw_hook_media_guard_and_roster():
    hook = str(HARNESS / "local" / "bin" / "emgw-hook")
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        (td_p / "run.json").write_text(json.dumps({"agents": ["task-specialist-01"]}))
        big_png = td_p / "huge.png"
        big_png.write_bytes(b"\x89PNG" + b"0" * 2_500_000)
        small_png = td_p / "small.png"
        small_png.write_bytes(b"\x89PNG" + b"0" * 100_000)

        def call(ev):
            p = subprocess.run([hook], input=json.dumps(ev), capture_output=True, text=True, check=True)
            return json.loads(p.stdout)

        # 1. Lead reading >2 MB PNG must be denied
        r1 = call({
            "hookEventName": "PreToolUse", "cwd": str(td_p),
            "conversationId": "root-1", "rootConversationId": "root-1",
            "toolCall": {"name": "read_file", "args": {"Path": str(big_png)}},
        })
        assert r1["decision"] == "deny" and "2.0 MB" in r1["reason"]

        # 2. Lead reading compact 100 KB PNG must be allowed
        r2 = call({
            "hookEventName": "PreToolUse", "cwd": str(td_p),
            "conversationId": "root-1", "rootConversationId": "root-1",
            "toolCall": {"name": "read_file", "args": {"Path": str(small_png)}},
        })
        assert r2["decision"] == "allow"

        # 3. Subagent reading >2 MB PNG is allowed (separate context!)
        r3 = call({
            "hookEventName": "PreToolUse", "cwd": str(td_p),
            "conversationId": "sub-1", "rootConversationId": "root-1",
            "toolCall": {"name": "read_file", "args": {"Path": str(big_png)}},
        })
        assert r3["decision"] == "allow"

        # 4. Non-roster subagent denied, roster subagent allowed
        r4 = call({
            "hookEventName": "PreToolUse", "cwd": str(td_p),
            "conversationId": "root-1", "rootConversationId": "root-1",
            "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "research"}},
        })
        assert r4["decision"] == "deny"
        r5 = call({
            "hookEventName": "PreToolUse", "cwd": str(td_p),
            "conversationId": "root-1", "rootConversationId": "root-1",
            "toolCall": {"name": "invoke_subagent", "args": {"TypeName": "task-specialist-01"}},
        })
        assert r5["decision"] == "allow"


def test_rendered_runs_exist_and_clean():
    manifest = json.loads((HARNESS / "runs" / "runs_manifest.json").read_text())
    assert set(manifest["runs"].keys()) == set(R.ALL_RUNS)
    for name, meta in manifest["runs"].items():
        assert meta["gemini_md_bytes"] < 24000
        assert len(meta["agents"]) == 16
        assert meta["model"] == "gemini-4-neon-xhigh"
        assert meta["monitor_model"] == "gemini-4-neon-xhigh"
        assert meta["validator_model"] == "gemini-4-neon-high"
        rdir = HARNESS / "runs" / name
        if meta["condition"] == "no_context":
            assert (rdir / "ORG.md").is_file() and not (rdir / "LIBRARY.md").exists() and not (rdir / "guidance").exists()
        else:
            assert (rdir / "LIBRARY.md").is_file() and (rdir / "guidance").is_dir()


def test_monitor_stage_snapshot_schema():
    cfg = MonitorConfig.load()
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        for name in ("test_het1_fc", "test_het1_nc"):
            r = R.run(name)
            mon = ExternalMonitor(
                r, cfg,
                monitor_dir=td_p / name / "mon",
                log_dir=td_p / name / "log",
                jobs_provider=lambda: [],
                prism_provider=lambda: {"tree": "notebook.md (10 B)", "model_files": [], "files": {"notebook.md": "# N"}},
            )
            snap, digest, sha = mon.stage_snapshot(1, "scheduled", [])
            assert (snap / "01_DIGEST.md").is_file()
            assert "model_refinement_tool_used" in digest
            assert len(sha) == 16


def test_emgw_hook_mon_sock_retry_on_recreate():
    import socket, threading
    hook = str(HARNESS / "local" / "bin" / "emgw-hook")
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        (td_p / "run.json").write_text(json.dumps({"agents": ["task-specialist-01"]}))
        sock_dir = td_p / "mon"
        sock_dir.mkdir(mode=0o700)
        sock_path = sock_dir / "m.sock"

        def serve_once(tag: str):
            if sock_path.exists():
                sock_path.unlink()
            srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            srv.bind(str(sock_path))
            srv.listen(1)
            conn, _ = srv.accept()
            _ = conn.recv(65536)
            conn.sendall((json.dumps({"inject_text": f"PING-{tag}"}) + "\n").encode())
            conn.close()
            srv.close()

        env = dict(os.environ, MON_SOCK=str(sock_path))
        ev = json.dumps({
            "hookEventName": "PreInvocation", "cwd": str(td_p),
            "conversationId": "root-1", "rootConversationId": "root-1",
            "invocationNum": 1, "initialNumSteps": 1,
        })
        # First connection
        t1 = threading.Thread(target=serve_once, args=("V1",), daemon=True)
        t1.start()
        p1 = subprocess.run([hook], input=ev, capture_output=True, text=True, check=True, env=env)
        t1.join(timeout=5)
        assert "PING-V1" in p1.stdout
        # Unlink & recreate socket at same path (simulating monitor_service restart)
        sock_path.unlink()
        t2 = threading.Thread(target=serve_once, args=("V2",), daemon=True)
        t2.start()
        p2 = subprocess.run([hook], input=ev, capture_output=True, text=True, check=True, env=env)
        t2.join(timeout=5)
        assert "PING-V2" in p2.stdout


if __name__ == "__main__":
    tests = [
        test_registry_and_sockets,
        test_deident_and_epu_timestamps,
        test_k8s_worker_and_agent_exec,
        test_monitor_and_validator_pathguard_isolation,
        test_emgw_hook_media_guard_and_roster,
        test_rendered_runs_exist_and_clean,
        test_monitor_stage_snapshot_schema,
        test_emgw_hook_mon_sock_retry_on_recreate,
    ]
    for fn in tests:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"\nALL {len(tests)}/{len(tests)} EXPT_HET1 UNIT TESTS PASSED.")
