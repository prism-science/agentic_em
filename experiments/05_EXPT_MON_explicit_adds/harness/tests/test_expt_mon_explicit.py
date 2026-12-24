#!/usr/bin/env python3
"""Unit and integration tests for EXPT_MON_wExplicitAdds."""
from __future__ import annotations

import base64
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HARNESS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HARNESS / "gateway"))

from emgw import deident, handin, podops, worker  # noqa: E402
from emgw import registry as R  # noqa: E402
from emgw.monitor_core import ExternalMonitor, GuardError, MonitorConfig, PathGuard  # noqa: E402


class TestExplicitAddsIsolationAndRender(unittest.TestCase):
    def test_socket_paths_and_isolation_from_expt_mon(self):
        for name in R.ALL_RUNS:
            r = R.run(name)
            for sock in (r.gw_socket, r.egress_socket, r.mon_socket, r.mon_egress_socket):
                self.assertLessEqual(len(str(sock)), 104, f"socket path too long ({len(str(sock))}): {sock}")
            self.assertGreaterEqual(r.sandbox_uid, 34000)
            self.assertTrue(r.deidentify)
            self.assertFalse(r.library)
            self.assertTrue(r.workspace_title.startswith("monx_"))
            self.assertIn("EXPT_MON_wExplicitAdds", r.work_dir)
            self.assertEqual(deident.scan(r.work_dir), [])
            self.assertEqual(deident.scan(r.workspace_title), [])

        self.assertEqual(worker.CONFIGMAP, "agentic-em-monx-pod-scripts")
        m = worker.statefulset_manifest(R.run("e2x_rep1"))
        self.assertEqual(m["metadata"]["labels"]["app.kubernetes.io/part-of"], "agentic-em-monx")
        mps = [v["mountPath"] for v in m["spec"]["template"]["spec"]["containers"][0]["volumeMounts"]]
        self.assertIn("/project", mps)
        self.assertIn("/data/movies", mps)

        binds = " ".join(podops.binds(R.run("e2x_rep1"), [f"{R.PROJECT_DIR}/J55"]))
        self.assertIn("/project/J55", binds)
        self.assertIn("/data/movies", binds)
        self.assertNotIn("EMPIAR", binds)
        self.assertNotIn("10853", binds)

    def test_rendered_run_requirements_and_cleanliness(self):
        d = HARNESS / "runs" / "e2x_rep1"
        gem = (d / "GEMINI.md").read_text()
        kck = (d / "KICKOFF.txt").read_text()
        self.assertLess(len(gem.encode("utf-8")), 24000)
        self.assertIn("Atomic model building, refinement, and model-guided map improvement (REQUIRED)", gem)
        self.assertIn("Mandatory multi-tool exploration (REQUIRED)", gem)
        self.assertIn("RELION", gem)
        self.assertIn("cryoDRGN", gem)
        self.assertIn("Topaz", gem)
        self.assertIn("crYOLO", gem)
        self.assertIn("EXPT_1/tools/weights/cryolo/", gem)
        self.assertIn("Phenix-refined atomic model", kck)
        self.assertFalse((d / "LIBRARY.md").exists())
        self.assertFalse((d / "guidance").exists())
        self.assertTrue((d / "ORG.md").is_file())
        self.assertTrue((d / "sequences" / "cortistatin14.fasta").is_file())
        for p in d.rglob("*"):
            if p.is_file() and p.suffix in (".md", ".txt", ".json", ".fasta"):
                self.assertEqual(deident.scan(p.read_text(errors="replace")), [], f"banned token in {p}")

    def test_path_guard_blocks_expt_mon(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            expt_mon_file = root / "EXPT_MON" / "harness" / "results" / "state.json"
            expt_mon_file.parent.mkdir(parents=True)
            expt_mon_file.write_text("{}")
            pg = PathGuard([root], MonitorConfig().deny_globs)
            with self.assertRaises(GuardError):
                pg.read_text(expt_mon_file)


class TestHandinAndExplicitAddsTelemetry(unittest.TestCase):
    def test_handin_pod_script_detects_model_files_and_rejects_symlinks(self):
        with tempfile.TemporaryDirectory() as td_s:
            wd = Path(td_s)
            (wd / "notebook.md").write_text("# nb\n")
            dv = wd / "deliverables"
            (dv / "model").mkdir(parents=True)
            (dv / "README.md").write_text("# readme\n")
            (dv / "route.md").write_text("# route\n")
            (dv / "model" / "refined.cif").write_text("data_model\n_atom_site.id 1\n")
            (dv / "model" / "link.pdb").symlink_to(dv / "model" / "refined.cif")
            (dv / "model" / "empty.pdb").write_text("")
            arg = base64.b64encode(json.dumps({"work_dir": str(wd), "job_files": [], "extra_sizes": []}).encode()).decode()
            p = subprocess.run([sys.executable, "-c", handin._POD_PY, arg], capture_output=True, text=True, check=True)
            res = json.loads(p.stdout)
            self.assertEqual(res["model_files"], ["model/refined.cif"])
            self.assertEqual(res["symlinks"], ["model/link.pdb"])

    def test_explicit_add_telemetry_tracks_tools_and_stages(self):
        gw = [
            {"tool": "pod", "decision": "allow", "argv": ["bg", "rel1", "relion_refine_mpi --i particles.star --gpu"]},
            {"tool": "pod", "decision": "allow", "argv": ["run", "cryodrgn train_vae particles.mrcs --zdim 8"]},
            {"tool": "pod", "decision": "allow", "argv": ["run", "phenix.real_space_refine map.mrc model.cif"]},
            {"tool": "pod", "decision": "allow", "argv": ["run", "deepemhancer -i map.mrc -o enh.mrc"]},
            {"tool": "pod", "decision": "deny", "argv": ["run", "cryolo_predict.py"]},
        ]
        jobs = [{"uid": "J15", "type": "topaz_extract", "status": "completed"}]
        tel = ExternalMonitor.extract_explicit_add_telemetry(
            gw, jobs, "deliverables/model/mrgprx2_cort14.cif (42000 B)\nnotebook.md (1000 B)"
        )
        self.assertEqual(tel["external_tool_call_counts"]["relion"], 1)
        self.assertEqual(tel["external_tool_call_counts"]["cryodrgn"], 1)
        self.assertEqual(tel["external_tool_call_counts"]["phenix"], 1)
        self.assertEqual(tel["external_tool_call_counts"]["topaz"], 1)
        self.assertEqual(tel["external_tool_call_counts"]["cryolo"], 0)   # denied call not counted
        self.assertIn("phenix.real_space_refine", tel["phenix_subcommands_seen"])
        self.assertTrue(all(tel["stage_coverage"].values()))
        self.assertEqual(tel["model_files_in_deliverables"], ["deliverables/model/mrgprx2_cort14.cif"])

    def test_monitor_digest_includes_explicit_add_sections(self):
        with tempfile.TemporaryDirectory() as td_s:
            td = Path(td_s)
            r = R.run("e2x_rep1")
            sb = td / "sb"
            (sb / "run").mkdir(parents=True)
            (sb / "run" / "GEMINI.md").write_text("# Brief\n")
            (sb / "run" / "KICKOFF.txt").write_text("Kickoff\n")
            mon = ExternalMonitor(
                r, MonitorConfig(),
                sandbox_dir=sb, monitor_dir=td / "m", log_dir=td / "l",
                runner=lambda p, s: {"text": '{"verdict":"on_track","summary":"ok"}', "session_id": "s1"},
                jobs_provider=lambda: [{"uid": "J50", "type": "nonuniform_refine_new", "title": "NU refine", "status": "completed", "gpus": 2}],
                prism_provider=lambda: {"tree": "notebook.md (500 B)", "model_files": [], "files": {"notebook.md": "# Only CryoSPARC so far"}},
            )
            snap, digest, _ = mon.stage_snapshot(1, "scheduled", [])
            self.assertIn("## 1b. Atomic Model & Phenix Status (REQUIRED)", digest)
            self.assertIn("## 1c. External Tools Exercised So Far (REQUIRED MULTI-TOOL BENCHMARKING)", digest)
            self.assertTrue((snap / "04_LOGBOOKS_AND_OUTPUTS" / "explicit_adds_telemetry.json").is_file())


if __name__ == "__main__":
    unittest.main(verbosity=2)
