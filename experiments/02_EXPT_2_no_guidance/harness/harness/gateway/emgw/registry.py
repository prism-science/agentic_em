"""Single source of truth for runs: who they are locally, on PRISM, and in CryoSPARC.

Everything that could differ between arms is derived here, the same way for every run.
"""
from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import yaml

HARNESS = Path(__file__).resolve().parents[2]          # .../EXPT_2/harness
EXPT_ROOT = HARNESS.parent                             # .../EXPT_2
# EXPT_2 keeps config/ at the experiment root, not inside harness/ as EXPT_1 did.
_SITE_PATH = next((p for p in (EXPT_ROOT / "config" / "site.yaml",
                               HARNESS / "config" / "site.yaml") if p.is_file()), None)
if _SITE_PATH is None:
    raise SystemExit("registry: cannot find config/site.yaml (looked in EXPT_2/config and EXPT_2/harness/config)")
SITE = yaml.safe_load(_SITE_PATH.read_text())

def config_path(name: str) -> Path:
    """Resolve a config file for either layout (EXPT_2 root, or EXPT_1's harness/config)."""
    for p in (EXPT_ROOT / "config" / name, HARNESS / "config" / name):
        if p.is_file():
            return p
    raise SystemExit(f"registry: cannot find config/{name}")

PROJECT_UID = SITE["cryosparc"]["project_uid"]          # P4, shared with EXPT_1
PROJECT_DIR = SITE["cryosparc"]["project_dir"].rstrip("/")
PREPROC_WS = SITE["cryosparc"]["preprocessing_workspace_uid"]  # W1
PREPROC_JOBS = ["J1", "J2", "J3", "J4", "J5", "J6"]   # all of W1 (verified 2026-11-02; re-checked at gateway start)
RAW_DIR = SITE["paths"]["raw_movies_dir"].rstrip("/")
EXPT_SHARED = "/mnt/diffuse-shared/agentic_EM/EXPT_2"     # EXPT_2's own work dirs
# The installed-software tree is SHARED with EXPT_1 and mounted READ-ONLY.
# Deliberate: byte-identical software in both experiments, so a capability
# difference cannot confound the comparison (same reasoning as the exec_path pin).
# There is no EXPT_2/tools tree (verified on the share 2026-11-30) and none is
# wanted - a second copy could drift. Only `tools/` is reachable: agent-exec's
# whitelist matches that exact path and nothing else under EXPT_1/, so
# EXPT_1/runs, EXPT_1/harness and the guidance library stay unreachable.
TOOLS_DIR = "/mnt/diffuse-shared/agentic_EM/EXPT_1/tools"
CRYOSPARC_URL = SITE["cryosparc"]["web_url"]
CRYOSPARC_EMAIL = "cryosparc-user@example.org"
MASTER_HOST = "cryosparc-master-0.cryosparc-master.diffuse.svc.cluster.local"
BASE_PORT = 61000
NAMESPACE = "diffuse"

GPUS = int(SITE["pods"]["gpus"])                       # 2 (PI decision)
POD_CPU = 24
POD_MEM_GI = 240
# 2026-11-22: after the PRISM rebuild the master runs CryoSPARC v5.1.2. The image (tag still says v5.0.7) installs the
# worker version given by CRYOSPARC_VERSION onto the software PVC, so it must match the master. Was:
#   cryosparc:v5.0.7-ubuntu22.04-2026-10-13.1@sha256:4d019af4f4b56de52b226c14346b3a500e71f7951f363cb24455dd37efa9c3d3
WORKER_IMAGE = ("registry.example.org/library/cryosparc:v5.0.7-ubuntu22.04-2026-11-12"
                "@sha256:2e39ffc16a110f8830dcb0bfe237639846e1da953d51eab6e8424c236b5cdc7c")
CRYOSPARC_VERSION = "v5.1.2"

RUN_RE = re.compile(r"^(arm[123]_rep[1-9]|setup_test2?)$")


# Local layout (everything inside the project; nothing in system folders):
SANDBOXES = HARNESS / "sandboxes"       # sandboxes/<run>/{run,home}: the run's working dir and its private HOME
SOCKDIR = HARNESS / "run"               # run/gw-<run>.sock, run/egress-<run>.sock (one pair per run = its identity)
# EXPT_2 keeps generated state at the experiment root, beside config/ and runs/
# (EXPT_1 kept it under harness/). Sockets stay under harness/ to keep the unix
# socket path short: the limit is 107 bytes and the longest is currently 102.
LOGS = EXPT_ROOT / "logs"               # logs/gateway/<run>/gateway.jsonl, logs/runs/<run>/stream.jsonl
RESULTS = EXPT_ROOT / "results"


@dataclasses.dataclass(frozen=True)
class Run:
    name: str            # arm2_rep1 / setup_test
    arm: str             # arm1..arm3 (for setup tests: the arm config being tested, set at render time)
    sandbox_uid: int     # 30021 (inside the pod; never 1500/0)
    pod_key: str         # arm2 / st1 -> statefulset cryosparc-worker-<pod_key>
    lane: str            # arm2 / st1
    work_dir: str        # absolute path on PRISM

    @property
    def gw_socket(self) -> Path:
        return SOCKDIR / f"gw-{self.name}.sock"

    @property
    def egress_socket(self) -> Path:
        return SOCKDIR / f"egress-{self.name}.sock"

    @property
    def sandbox_dir(self) -> Path:
        return SANDBOXES / self.name

    WS_PREFIX = "x2_"          # must match render_runs.WS_PREFIX

    @property
    def workspace_title(self) -> str:
        """CryoSPARC workspace title for this run.

        PREFIXED because EXPT_2 shares project P4 with EXPT_1, which already has
        workspaces titled arm1_rep1 / arm2_rep1 / arm3_rep1 holding its COMPLETED
        runs. Broker.own_ws() resolves by title, so an unprefixed EXPT_2 run would
        silently attach to EXPT_1's finished workspace and inherit a full worked
        solution. Verified against the live project 2026-11-30.
        """
        return f"{self.WS_PREFIX}{self.name}"

    @property
    def statefulset(self) -> str:
        return f"cryosparc-worker-{self.pod_key}"

    @property
    def pod(self) -> str:
        return f"{self.statefulset}-0"

    @property
    def worker_host(self) -> str:
        return f"{self.pod}.cryosparc-worker.{NAMESPACE}.svc.cluster.local"


# Prefix for Kubernetes StatefulSets, CryoSPARC lanes and sandbox UIDs.
#
# EXPT_1 already owns StatefulSets cryosparc-worker-arm{1,2,3} and CryoSPARC
# lanes arm1/arm2/arm3, and its reps 2-3 have not run yet. Without this prefix
# the launcher's `kubectl apply` would OVERWRITE EXPT_1's StatefulSets (changing
# their mounts and labels to EXPT_2's) and re-register its lanes - breaking the
# experiment we are comparing against. Same failure class as the workspace-title
# collision: silent, and invisible until EXPT_1 next runs.
POD_PREFIX = "x2"
LANE_PREFIX = "x2_"


def run(name: str, test_arm: str = "arm1") -> Run:
    if not RUN_RE.match(name):
        raise ValueError(f"unknown run {name!r}")
    if name.startswith("arm"):
        a, r = int(name[3]), int(name[8])
        # sandbox uid 31NM (EXPT_1 used 30NM) so the two never share a uid either
        return Run(name, f"arm{a}", 31000 + 10 * a + r,
                   f"{POD_PREFIX}arm{a}", f"{LANE_PREFIX}arm{a}", f"{EXPT_SHARED}/runs/{name}")
    i = 2 if name.endswith("2") else 1
    return Run(name, test_arm, 31040 + i,
               f"{POD_PREFIX}st{i}", f"{LANE_PREFIX}st{i}", f"{EXPT_SHARED}/setup_test/{name}")


def staging_dir(run_name: str) -> str:
    """Per-run import dir on the CryoSPARC volume (inside the project dir; writable only from that run's sandbox)."""
    return f"{PROJECT_DIR}/agentic_staging/{run_name}"


ALL_RUNS = [f"arm{a}_rep{r}" for a in (1, 2, 3) for r in (1, 2, 3)] + ["setup_test", "setup_test2"]
