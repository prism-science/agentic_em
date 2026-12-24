"""Single source of truth for EXPT_MON_VAL runs (EXPT_2 + External Monitor + Per-Task Validators + Explicit Adds).

Isolation from all earlier experiments on shared cluster `diffuse` and CryoSPARC project `P4`:
  EXPT_1                 : no prefix,    uid 30NM
  EXPT_2                 : "x2",         uid 31NM
  EXPT_1_AG              : "ag",         uid 32NM
  EXPT_MON               : "mon_",       uid 3310R / 3320R / 3340I
  EXPT_MON_wExplicitAdds : "monx_",      uid 3410R (e2x_repR) / 34401 (test_e2x)
  EXPT_MON_VAL           : "monv_",      uid 3510R (e2xv_repR) / 35401 (test_e2xv)

Socket directory lives at EXPT_MON_VAL/r/ with 1-letter prefixes so every AF_UNIX socket path
stays <= 102 bytes (well under Linux's 107-byte sun_path limit).
"""
from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import yaml

HARNESS = Path(__file__).resolve().parents[2]          # .../EXPT_MON_VAL/harness
EXPT_ROOT = HARNESS.parent                             # .../EXPT_MON_VAL
SITE = yaml.safe_load((HARNESS / "config" / "site.yaml").read_text())

PROJECT_UID = SITE["cryosparc"]["project_uid"]          # P4
PROJECT_DIR = SITE["cryosparc"]["project_dir"].rstrip("/")
PREPROC_WS = SITE["cryosparc"]["preprocessing_workspace_uid"]  # W1
PREPROC_JOBS = ["J1", "J2", "J3", "J4", "J5", "J6"]
RAW_DIR = "/mnt/cryosparc-data/raw/EMPIAR-10853"
EXPT_SHARED = "/mnt/diffuse-shared/agentic_EM/EXPT_MON_VAL"
TOOLS_DIR = "/mnt/diffuse-shared/agentic_EM/EXPT_1/tools"
CRYOSPARC_URL = SITE["cryosparc"]["web_url"]
CRYOSPARC_EMAIL = "cryosparc-user@example.org"
MASTER_HOST = "cryosparc-master-0.cryosparc-master.diffuse.svc.cluster.local"
BASE_PORT = 61000
NAMESPACE = "diffuse"

GPUS = int(SITE["pods"]["gpus"])                       # 2 x H200
POD_CPU = 24
POD_MEM_GI = 240
WORKER_IMAGE = ("registry.example.org/library/cryosparc:v5.0.7-ubuntu22.04-2026-11-12"
                "@sha256:2e39ffc16a110f8830dcb0bfe237639846e1da953d51eab6e8424c236b5cdc7c")
CRYOSPARC_VERSION = "v5.1.2"
PINNED_MODEL = "gemini-4-neon-high"
AGY_VERSION = "1.5.25"

RUN_RE = re.compile(r"^(e2xv_rep[1-9]|test_e2xv)$")

# Local layout (sockets in EXPT_MON_VAL/r/ to stay <= 102 bytes):
SANDBOXES = HARNESS / "sandboxes"
MONITOR_STATE = HARNESS / "monitor_state"
SOCKDIR = EXPT_ROOT / "r"
LOGS = HARNESS / "logs"
RESULTS = HARNESS / "results"


@dataclasses.dataclass(frozen=True)
class Run:
    name: str            # e2xv_rep1..3 | test_e2xv
    arm: str             # e2x_arm2vm
    condition: str       # expt2_explicit_adds_val
    deidentify: bool     # True (EXPT_2 de-identified)
    library: bool        # False (no guidance library)
    sandbox_uid: int     # 35101..35103, 35401
    pod_key: str         # monv2 | monvst
    lane: str            # monv_e2x | monv_st
    work_dir: str        # absolute path on PRISM NFS

    WS_PREFIX = "monv_"

    @property
    def gw_socket(self) -> Path:
        return SOCKDIR / f"g-{self.name}.sock"

    @property
    def egress_socket(self) -> Path:
        return SOCKDIR / f"e-{self.name}.sock"

    @property
    def mon_socket(self) -> Path:
        return SOCKDIR / f"m-{self.name}.sock"

    @property
    def mon_egress_socket(self) -> Path:
        return SOCKDIR / f"x-{self.name}.sock"

    @property
    def val_egress_socket(self) -> Path:
        return SOCKDIR / f"v-{self.name}.sock"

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
    if name.startswith("e2xv_rep"):
        r = int(name.rsplit("rep", 1)[1])
        return Run(name=name, arm="e2x_arm2vm", condition="expt2_explicit_adds_val", deidentify=True, library=False,
                   sandbox_uid=35100 + r, pod_key="monv2", lane="monv_e2x",
                   work_dir=f"{EXPT_SHARED}/runs/{name}")
    return Run(name=name, arm=test_arm or "e2x_arm2vm", condition="expt2_explicit_adds_val", deidentify=True, library=False,
               sandbox_uid=35401, pod_key="monvst", lane="monv_st",
               work_dir=f"{EXPT_SHARED}/setup_test/{name}")


def staging_dir(run_name: str, *, alias: bool = False) -> str:
    base = "/project" if alias else PROJECT_DIR
    return f"{base}/agentic_staging/{Run.WS_PREFIX}{run_name}"


REAL_RUNS = [f"e2xv_rep{r}" for r in (1, 2, 3)]
ALL_RUNS = REAL_RUNS + ["test_e2xv"]
