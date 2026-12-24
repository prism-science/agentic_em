"""Single source of truth for runs: who they are locally, on PRISM, and in CryoSPARC.

Everything that could differ between arms is derived here, the same way for every run.
"""
from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import yaml

HARNESS = Path(__file__).resolve().parents[2]          # .../EXPT_1/harness
SITE = yaml.safe_load((HARNESS / "config" / "site.yaml").read_text())

PROJECT_UID = SITE["cryosparc"]["project_uid"]          # P2
PROJECT_DIR = SITE["cryosparc"]["project_dir"].rstrip("/")
PREPROC_WS = SITE["cryosparc"]["preprocessing_workspace_uid"]  # W1
PREPROC_JOBS = ["J1", "J2", "J3", "J4", "J5", "J6"]   # all of W1 (verified 2026-11-02; re-checked at gateway start)
RAW_DIR = "/mnt/cryosparc-data/raw/EMPIAR-10853"
EXPT_SHARED = "/mnt/diffuse-shared/agentic_EM/EXPT_1_AG"
# Installed software tree is shared with EXPT_1 and mounted read-only (identical tools, no drift).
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
LOGS = HARNESS / "logs"                 # logs/gateway/<run>/gateway.jsonl, logs/runs/<run>/stream.jsonl
RESULTS = HARNESS / "results"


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

    WS_PREFIX = "ag_"          # must match the prefixes below

    @property
    def workspace_title(self) -> str:
        """CryoSPARC workspace title for this run.

        PREFIXED because EXPT_1_AG shares project P4 with EXPT_1 and EXPT_2, which already
        hold workspaces titled arm1_rep1... (EXPT_1) and x2_arm1_rep1... (EXPT_2).
        Same reasoning as EXPT_2's WS_PREFIX = "x2_".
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


# EXPT_1_AG runs on the same cluster and the same CryoSPARC project as EXPT_1 and EXPT_2,
# so pods, lanes, workspaces and sandbox uids must not collide with either.
#   EXPT_1 : no prefix,  uid 30NM
#   EXPT_2 : "x2",       uid 31NM
#   EXPT_1_AG : "ag",    uid 32NM
POD_PREFIX = "ag"
LANE_PREFIX = "ag_"


def run(name: str, test_arm: str = "arm1") -> Run:
    if not RUN_RE.match(name):
        raise ValueError(f"unknown run {name!r}")
    if name.startswith("arm"):
        a, r = int(name[3]), int(name[8])
        return Run(name, f"arm{a}", 32000 + 10 * a + r,
                   f"{POD_PREFIX}arm{a}", f"{LANE_PREFIX}arm{a}", f"{EXPT_SHARED}/runs/{name}")
    i = 2 if name.endswith("2") else 1
    return Run(name, test_arm, 32040 + i,
               f"{POD_PREFIX}st{i}", f"{LANE_PREFIX}st{i}", f"{EXPT_SHARED}/setup_test/{name}")


def staging_dir(run_name: str) -> str:
    """Per-run import dir on the CryoSPARC volume (inside the project dir; writable only from that run's sandbox)."""
    return f"{PROJECT_DIR}/agentic_staging/{Run.WS_PREFIX}{run_name}"


ALL_RUNS = [f"arm{a}_rep{r}" for a in (1, 2, 3) for r in (1, 2, 3)] + ["setup_test", "setup_test2"]
