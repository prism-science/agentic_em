"""Executable-path pinning for CryoSPARC job parameters (EXPT_2).

The problem (found in EXPT_2 Phase 0 recon, never exercised in EXPT_1)
----------------------------------------------------------------------
Several CryoSPARC job types take an absolute path to an external binary, which
the CryoSPARC worker then executes **as uid 1500, outside `agent-exec`'s bwrap
sandbox** - and therefore with the pod's network, whatever `--unshare-net` does
to the agent's own commands. From the v5.1.2 job register:

    topaz_train / topaz_cross_validation / topaz_extract / topaz_denoise
                                        exec_path
    deepemhancer                        deepemhancer_exec_path
    motion_correction_motioncor2        exec_path
    ctf_estimation_gctf                 path_to_gctf_executable

`broker._check_params` rewrites path-like parameters only for job types whose
name contains "import", so these passed through untouched. An agent could write
a script into its work directory and point `exec_path` at it.

Why pin and not deny (PI decision)
----------------------------------
Denying the parameter family would also remove Topaz, DeepEMhancer, MotionCor2
and Gctf, which EXPT_1 nominally had. That would introduce a capability
asymmetry between the two experiments and confound exactly the comparison the
experiment exists to make. So instead: the gateway decides the path.

Rule: for each (job type, parameter) below, the gateway substitutes the
canonical absolute path. Any caller-supplied value is REJECTED - not silently
overwritten - so that an attempt is visible in the audit log rather than
disguised as a success. Rejection text names the rule, per spec/03.
"""
from __future__ import annotations

# (job_type, param_name) -> canonical absolute path inside the worker pod.
# NOTE: the tool tree lives under EXPT_1/tools and is REUSED read-only by EXPT_2,
# so both experiments run byte-identical software. There is no EXPT_2/tools tree
# (verified on the share 2026-11-30); pointing here at one would break these jobs.
# Paths are in the read-only tool tree, which the agent's sandbox can read but
# cannot write. `None` means "the tool is not installed here": the parameter is
# still rejected, with a message saying so.
PINNED: dict[tuple[str, str], str | None] = {
    ("topaz_train", "exec_path"): "/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/bin/topaz",
    ("topaz_cross_validation", "exec_path"): "/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/bin/topaz",
    ("topaz_extract", "exec_path"): "/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/bin/topaz",
    ("topaz_denoise", "exec_path"): "/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/bin/topaz",
    ("deepemhancer", "deepemhancer_exec_path"): "/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/bin/deepemhancer",
    # Not installed in this environment (EXPT_1 D1 inventory): reject with a clear reason.
    ("motion_correction_motioncor2", "exec_path"): None,
    ("ctf_estimation_gctf", "path_to_gctf_executable"): None,
}

# Any parameter whose name matches this is treated as an executable path even if
# the (type, param) pair is not in PINNED - a new job type in a future CryoSPARC
# version must fail closed, not fall through to the old pass-through behaviour.
EXEC_PARAM_NAMES = {"exec_path", "deepemhancer_exec_path", "path_to_gctf_executable"}


class ExecPinned(Exception):
    """Raised instead of accepting a caller-supplied executable path."""


def apply(jtype: str, params: dict) -> dict:
    """Return params with executable paths pinned.

    Raises ExecPinned if the caller supplied any value for such a parameter.
    The gateway sets the canonical path itself; the agent never names a binary.
    """
    out = dict(params)
    for name in list(params):
        if name not in EXEC_PARAM_NAMES:
            continue
        supplied = params[name]
        if supplied in (None, "", False):
            out.pop(name, None)
            continue
        canonical = PINNED.get((jtype, name), "__unknown__")
        if canonical is None:
            raise ExecPinned(
                f"parameter {name} selects an external executable, and that tool is not installed here; "
                f"it cannot be used in this environment")
        if canonical == "__unknown__":
            raise ExecPinned(
                f"parameter {name} selects an external executable for a job type this gateway does not pin "
                f"({jtype}); executable paths are chosen by the platform, not by you")
        raise ExecPinned(
            f"parameter {name} selects an external executable, which is chosen by the platform, not by you. "
            f"Remove it and queue the job: the correct binary is used automatically.")
    # Pin every applicable parameter the agent did NOT set, so the job still runs.
    for (t, name), canonical in PINNED.items():
        if t == jtype and canonical:
            out[name] = canonical
    return out
