"""Single source of truth for EXPT_MON runs: EXPT_1 and EXPT_2 Arm2+Monitor concurrently.

Isolation from earlier experiments on the same cluster and CryoSPARC project P4:
  EXPT_1    : no prefix,     uid 30NM
  EXPT_2    : "x2",          uid 31NM
  EXPT_1_AG : "ag",          uid 32NM
  EXPT_MON  : "mon_",        uid 3310R (EXPT_1), 3320R (EXPT_2), 3340I (setup tests)

Socket directory lives at EXPT_MON/run/ (not EXPT_MON/harness/run/) with 2-letter prefixes
so every Unix socket path stays <= 96 bytes (well under Linux's 107-byte AF_UNIX limit).
"""
from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import yaml

HARNESS = Path(__file__).resolve().parents[2]          # .../EXPT_MON/harness
EXPT_ROOT = HARNESS.parent                             # .../EXPT_MON
SITE = yaml.safe_load((HARNESS / "config" / "site.yaml").read_text())

PROJECT_UID = SITE["cryosparc"]["project_uid"]          # P4
PROJECT_DIR = SITE["cryosparc"]["project_dir"].rstrip("/")
PREPROC_WS = SITE["cryosparc"]["preprocessing_workspace_uid"]  # W1
PREPROC_JOBS = ["J1", "J2", "J3", "J4", "J5", "J6"]
RAW_DIR = "/mnt/cryosparc-data/raw/EMPIAR-10853"
EXPT_SHARED = "/mnt/diffuse-shared/agentic_EM/EXPT_MON"
TOOLS_DIR = "/mnt/diffuse-shared/agentic_EM/EXPT_1/tools"
CRYOSPARC_URL = SITE["cryosparc"]["web_url"]
CRYOSPARC_EMAIL = "cryosparc-user@example.org"
MASTER_HOST = "cryosparc-master-0.cryosparc-master.diffuse.svc.cluster.local"
BASE_PORT = 61000
NAMESPACE = "diffuse"

GPUS = int(SITE["pods"]["gpus"])                       # 2 x H200 per condition (4 H200 concurrently)
POD_CPU = 24
POD_MEM_GI = 240
WORKER_IMAGE = ("registry.example.org/library/cryosparc:v5.0.7-ubuntu22.04-2026-11-12"
                "@sha256:2e39ffc16a110f8830dcb0bfe237639846e1da953d51eab6e8424c236b5cdc7c")
CRYOSPARC_VERSION = "v5.1.2"
PINNED_MODEL = "gemini-4-neon-high"
AGY_VERSION = "1.5.25"

RUN_RE = re.compile(r"^(e[12]_arm2m_rep[1-9]|test_e[12])$")

# Local layout (everything inside EXPT_MON; sockets in EXPT_MON/run to stay <= 96 bytes):
SANDBOXES = HARNESS / "sandboxes"
MONITOR_STATE = HARNESS / "monitor_state"
SOCKDIR = EXPT_ROOT / "run"
LOGS = HARNESS / "logs"
RESULTS = HARNESS / "results"


@dataclasses.dataclass(frozen=True)
class Run:
    name: str            # e1_arm2m_rep1 | e2_arm2m_rep1 | test_e1 | test_e2
    arm: str             # e1_arm2m | e2_arm2m
    condition: str       # expt1 | expt2
    deidentify: bool     # False for expt1, True for expt2
    library: bool        # True for expt1, False for expt2
    sandbox_uid: int     # 33101..33103, 33201..33203, 33401..33402
    pod_key: str         # mone1 | mone2 | monst1 | monst2
    lane: str            # mon_e1 | mon_e2 | mon_st1 | mon_st2
    work_dir: str        # absolute path on PRISM NFS

    WS_PREFIX = "mon_"

    @property
    def gw_socket(self) -> Path:
        return SOCKDIR / f"gw-{self.name}.sock"

    @property
    def egress_socket(self) -> Path:
        return SOCKDIR / f"eg-{self.name}.sock"

    @property
    def mon_socket(self) -> Path:
        return SOCKDIR / f"mn-{self.name}.sock"

    @property
    def mon_egress_socket(self) -> Path:
        return SOCKDIR / f"me-{self.name}.sock"

    @property
    def sandbox_dir(self) -> Path:
        return SANDBOXES / self.name

    @property
    def monitor_dir(self) -> Path:
        return MONITOR_STATE / self.name

    @property
    def workspace_title(self) -> str:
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


def run(name: str, test_arm: str | None = None) -> Run:
    if not RUN_RE.match(name):
        raise ValueError(f"unknown run {name!r}")
    if name.startswith("e1_arm2m_rep"):
        r = int(name.rsplit("rep", 1)[1])
        return Run(name=name, arm="e1_arm2m", condition="expt1", deidentify=False, library=True,
                   sandbox_uid=33100 + r, pod_key="mone1", lane="mon_e1",
                   work_dir=f"{EXPT_SHARED}/runs/{name}")
    if name.startswith("e2_arm2m_rep"):
        r = int(name.rsplit("rep", 1)[1])
        return Run(name=name, arm="e2_arm2m", condition="expt2", deidentify=True, library=False,
                   sandbox_uid=33200 + r, pod_key="mone2", lane="mon_e2",
                   work_dir=f"{EXPT_SHARED}/runs/{name}")
    if name == "test_e1":
        return Run(name=name, arm=test_arm or "e1_arm2m", condition="expt1", deidentify=False, library=True,
                   sandbox_uid=33401, pod_key="monst1", lane="mon_st1",
                   work_dir=f"{EXPT_SHARED}/setup_test/{name}")
    return Run(name=name, arm=test_arm or "e2_arm2m", condition="expt2", deidentify=True, library=False,
               sandbox_uid=33402, pod_key="monst2", lane="mon_st2",
               work_dir=f"{EXPT_SHARED}/setup_test/{name}")


def staging_dir(run_name: str, *, alias: bool = False) -> str:
    """Per-run import dir on the CryoSPARC volume."""
    base = "/project" if alias else PROJECT_DIR
    return f"{base}/agentic_staging/{Run.WS_PREFIX}{run_name}"


REAL_RUNS = [f"e1_arm2m_rep{r}" for r in (1, 2, 3)] + [f"e2_arm2m_rep{r}" for r in (1, 2, 3)]
ALL_RUNS = REAL_RUNS + ["test_e1", "test_e2"]
