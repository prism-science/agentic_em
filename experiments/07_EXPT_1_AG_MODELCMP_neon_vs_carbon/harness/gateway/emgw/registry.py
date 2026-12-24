"""Single source of truth for EXPT_1_AG_MODELCMP runs (Gemini 4 Neon-xhigh vs Carbon-high).

Isolation from all earlier experiments on shared cluster `diffuse` and CryoSPARC project `P4`:
  EXPT_1                 : no prefix,    uid 30NM
  EXPT_2                 : "x2",         uid 31NM
  EXPT_1_AG              : "ag",         uid 32NM
  EXPT_MON               : "mon_",       uid 3310R / 3320R / 3340I
  EXPT_MON_wExplicitAdds : "monx_",      uid 3410R / 34401
  EXPT_1_AG_MODELCMP     : "mc_",        uid 35{1|2}{A}{R} / 3540{1|2}

Socket directory lives at EXPT_1_AG_MODELCMP/r/ with 1-letter prefixes (g-, e-, d-) so every
AF_UNIX socket path stays <= 102 bytes (well under Linux's 107-byte sun_path limit).
"""
from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import yaml

HARNESS = Path(__file__).resolve().parents[2]          # .../EXPT_1_AG_MODELCMP/harness
EXPT_ROOT = HARNESS.parent                             # .../EXPT_1_AG_MODELCMP
SITE = yaml.safe_load((HARNESS / "config" / "site.yaml").read_text())

PROJECT_UID = SITE["cryosparc"]["project_uid"]          # P4
PROJECT_DIR = SITE["cryosparc"]["project_dir"].rstrip("/")
PREPROC_WS = SITE["cryosparc"]["preprocessing_workspace_uid"]  # W1
PREPROC_JOBS = ["J1", "J2", "J3", "J4", "J5", "J6"]   # all of W1
RAW_DIR = "/mnt/cryosparc-data/raw/EMPIAR-10853"
EXPT_SHARED = "/mnt/diffuse-shared/agentic_EM/EXPT_1_AG_MODELCMP"
# Installed software tree is shared with EXPT_1 and mounted read-only (identical tools, no drift).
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
AGY_VERSION = "1.5.30"

MODELS: dict[str, str] = {
    "nx": "gemini-4-neon-xhigh",
    "ch": "gemini-4-carbon-high",
}
MODEL_NUM: dict[str, int] = {"nx": 1, "ch": 2}

RUN_RE = re.compile(r"^((?:nx|ch)_arm[123]_rep[1-9]|test_(?:nx|ch))$")

# Local layout (sockets in EXPT_1_AG_MODELCMP/r/ to stay <= 102 bytes):
SANDBOXES = HARNESS / "sandboxes"
SOCKDIR = EXPT_ROOT / "r"
LOGS = HARNESS / "logs"
RESULTS = HARNESS / "results"


@dataclasses.dataclass(frozen=True)
class Run:
    name: str            # nx_arm3_rep1 / ch_arm3_rep1 / nx_arm2_rep1 / ch_arm2_rep1 / test_nx / test_ch
    arm: str             # arm1..arm3
    model_key: str       # nx | ch
    model: str           # gemini-4-neon-xhigh | gemini-4-carbon-high
    sandbox_uid: int     # 35131, 35231, 35121, 35221, 35401, 35402
    pod_key: str         # mcnx3 / mcch3 / mcnx2 / mcch2 / mcst1 / mcst2
    lane: str            # mc_nx3 / mc_ch3 / mc_nx2 / mc_ch2 / mc_st1 / mc_st2
    work_dir: str        # absolute path on PRISM NFS

    WS_PREFIX = "mc_"    # MUST match render_runs.WS_PREFIX

    @property
    def gw_socket(self) -> Path:
        return SOCKDIR / f"g-{self.name}.sock"

    @property
    def egress_socket(self) -> Path:
        return SOCKDIR / f"e-{self.name}.sock"

    @property
    def sandbox_dir(self) -> Path:
        return SANDBOXES / self.name

    @property
    def workspace_title(self) -> str:
        """CryoSPARC workspace title for this run (prefixed mc_ inside shared P4)."""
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


POD_PREFIX = "mc"
LANE_PREFIX = "mc_"


def run(name: str, test_arm: str = "arm3") -> Run:
    if not RUN_RE.match(name):
        raise ValueError(f"unknown run {name!r}")
    if name.startswith("test_"):
        mk = name.split("_", 1)[1]
        idx = MODEL_NUM[mk]
        return Run(
            name=name,
            arm=test_arm,
            model_key=mk,
            model=MODELS[mk],
            sandbox_uid=35400 + idx,
            pod_key=f"{POD_PREFIX}st{idx}",
            lane=f"{LANE_PREFIX}st{idx}",
            work_dir=f"{EXPT_SHARED}/setup_test/{name}",
        )
    mk, arm_s, rep_s = name.split("_")
    a = int(arm_s[3:])
    r = int(rep_s[3:])
    return Run(
        name=name,
        arm=arm_s,
        model_key=mk,
        model=MODELS[mk],
        sandbox_uid=35000 + 100 * MODEL_NUM[mk] + 10 * a + r,
        pod_key=f"{POD_PREFIX}{mk}{a}",
        lane=f"{LANE_PREFIX}{mk}{a}",
        work_dir=f"{EXPT_SHARED}/runs/{name}",
    )


def staging_dir(run_name: str) -> str:
    """Per-run import dir on the CryoSPARC volume (inside P4; writable only from that run's sandbox)."""
    return f"{PROJECT_DIR}/agentic_staging/{Run.WS_PREFIX}{run_name}"


REAL_RUNS = [f"{mk}_arm{a}_rep{r}" for mk in ("nx", "ch") for a in (1, 2, 3) for r in (1, 2, 3)]
ALL_RUNS = REAL_RUNS + ["test_nx", "test_ch"]
