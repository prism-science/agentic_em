"""Single source of truth for EXPT_HET1 runs (full_context vs no_context on arm2mv).

Isolation from all earlier experiments on shared cluster `diffuse` (and dedicated CryoSPARC project `P6`):
  EXPT_1                 : P2/P4, no prefix, uid 30NM
  EXPT_2                 : P4,    "x2",      uid 31NM
  EXPT_1_AG              : P4,    "ag",      uid 32NM
  EXPT_MON               : P4,    "mon_",    uid 3310R / 3320R / 3340I
  EXPT_MON_wExplicitAdds : P4,    "monx_",   uid 3410R / 34401
  EXPT_MON_VAL           : P4,    "monv_",   uid 3510R / 35401
  EXPT_HET1              : P6,    "h1_",     uid 3610R (het1_fc_repR) / 3620R (het1_nc_repR) / 36401..2 (tests)

Socket directory lives at EXPT_HET1/r/ with 1-letter prefixes so every AF_UNIX socket path
stays <= 95 bytes (well under Linux's 107-byte sun_path limit).
"""
from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import yaml

HARNESS = Path(__file__).resolve().parents[2]          # .../EXPT_HET1/harness
EXPT_ROOT = HARNESS.parent                             # .../EXPT_HET1
SITE = yaml.safe_load((HARNESS / "config" / "site.yaml").read_text())

PROJECT_UID = SITE["cryosparc"]["project_uid"]          # P6
PROJECT_TITLE = SITE["cryosparc"]["project_title"]      # AgenticEM - Dataset 2
PROJECT_DIR = SITE["cryosparc"]["project_dir"].rstrip("/")
PREPROC_WS = SITE["cryosparc"]["preprocessing_workspace_uid"]      # W1
PREPROC_WS_TITLE = SITE["cryosparc"]["preprocessing_workspace_title"]  # initial_processing
PREPROC_JOBS = ["J1", "J2", "J3"]
RAW_DIR = SITE["paths"]["raw_movies_dir"].rstrip("/")   # /mnt/cryosparc-data/raw/dataset_2
EXPT_SHARED = "/mnt/diffuse-shared/agentic_EM/EXPT_HET1"
TOOLS_DIR = SITE["paths"]["tools_dir"].rstrip("/")
TOOLS_OVERLAY_DIR = SITE["paths"]["tools_overlay_dir"].rstrip("/")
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
PINNED_MODEL = SITE["agent_cli"]["model"]               # gemini-4-neon-xhigh
MONITOR_MODEL = SITE["agent_cli"]["monitor_model"]      # gemini-4-neon-xhigh
VALIDATOR_MODEL = SITE["agent_cli"]["validator_model"]  # gemini-4-neon-high
AGY_VERSION = SITE["agent_cli"]["version"]              # 1.5.25

RUN_RE = re.compile(r"^(het1_(?:fc|nc)_rep[1-9]|test_het1_(?:fc|nc))$")

# Local layout (sockets in EXPT_HET1/r/ to stay <= 95 bytes):
SANDBOXES = HARNESS / "sandboxes"
MONITOR_STATE = HARNESS / "monitor_state"
SOCKDIR = EXPT_ROOT / "r"
LOGS = HARNESS / "logs"
RESULTS = HARNESS / "results"


@dataclasses.dataclass(frozen=True)
class Run:
    name: str            # het1_fc_rep1..3 | het1_nc_rep1..3 | test_het1_fc | test_het1_nc
    arm: str             # arm2mv
    condition: str       # full_context | no_context
    deidentify: bool     # False (full_context) | True (no_context)
    library: bool        # True (full_context) | False (no_context)
    sandbox_uid: int     # 36101..36103 (fc), 36201..36203 (nc), 36401 (test_fc), 36402 (test_nc)
    pod_key: str         # h1fc | h1nc | h1fc2 | h1nc2 | h1st
    lane: str            # h1_fc | h1_nc | h1_fc2 | h1_nc2 | h1_st
    work_dir: str        # absolute path on PRISM NFS

    WS_PREFIX = "h1_"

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
    def mon_sock_dir(self) -> Path:
        return SOCKDIR / f"ms-{self.name}"

    @property
    def mon_dir_socket(self) -> Path:
        return self.mon_sock_dir / "m.sock"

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
    if name.startswith("het1_fc_rep"):
        r = int(name.rsplit("rep", 1)[1])
        pk, ln = ("h1fc2", "h1_fc2") if r == 2 else ("h1fc", "h1_fc")
        return Run(name=name, arm="arm2mv", condition="full_context", deidentify=False, library=True,
                   sandbox_uid=36100 + r, pod_key=pk, lane=ln,
                   work_dir=f"{EXPT_SHARED}/runs/{name}")
    if name.startswith("het1_nc_rep"):
        r = int(name.rsplit("rep", 1)[1])
        pk, ln = ("h1nc2", "h1_nc2") if r == 2 else ("h1nc", "h1_nc")
        return Run(name=name, arm="arm2mv", condition="no_context", deidentify=True, library=False,
                   sandbox_uid=36200 + r, pod_key=pk, lane=ln,
                   work_dir=f"{EXPT_SHARED}/runs/{name}")
    if name == "test_het1_fc":
        return Run(name=name, arm=test_arm or "arm2mv", condition="full_context", deidentify=False, library=True,
                   sandbox_uid=36401, pod_key="h1st", lane="h1_st",
                   work_dir=f"{EXPT_SHARED}/setup_test/{name}")
    return Run(name=name, arm=test_arm or "arm2mv", condition="no_context", deidentify=True, library=False,
               sandbox_uid=36402, pod_key="h1st", lane="h1_st",
               work_dir=f"{EXPT_SHARED}/setup_test/{name}")


def staging_dir(run_name: str, *, alias: bool = False) -> str:
    base = "/project" if alias else PROJECT_DIR
    return f"{base}/agentic_staging/{Run.WS_PREFIX}{run_name}"


REAL_RUNS = [f"het1_fc_rep{r}" for r in (1, 2, 3)] + [f"het1_nc_rep{r}" for r in (1, 2, 3)]
ALL_RUNS = REAL_RUNS + ["test_het1_fc", "test_het1_nc"]
