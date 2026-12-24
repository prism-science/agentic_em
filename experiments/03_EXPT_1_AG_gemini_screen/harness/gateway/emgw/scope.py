"""Specialist scope (spec/08): which CryoSPARC job types an arm-3 job expert may create.

Attribution comes from the PreToolUse hook (hook input `agent_type` = the subagent's frontmatter name), which
tags each `cs`/`pod` call. Enforced only for arm3 job experts (job-<tool>), applied identically wherever an
arm3 configuration runs. The lead (no agent_type), `new-job-expert` (scope named in a free-text brief) and arm2
task specialists are not enforced; they are logged and audited.
"""
from __future__ import annotations

from . import registry as R

# Mechanical helpers every job expert may create (must be named in its report): imports and External jobs.
HELPERS = {"import_volumes", "import_particles", "import_templates", "import_micrographs",
           "import_result_group", "snowflake"}

# job-<by_tool doc stem> -> CryoSPARC v5.0.7 job types of that tool (from the job register, 2026-11-02).
JOB_EXPERT_TYPES: dict[str, set[str]] = {
    "job-2d-classification": {"class_2D_new", "class_2D", "select_2D", "reference_select_2D", "reconstruct_2D"},
    "job-3d-classification": {"class_3D", "regroup_3D_new", "regroup_3D", "reorder_3D", "reference_select_3D"},
    "job-ab-initio-reconstruction": {"homo_abinit", "gshr_abinit"},
    "job-blob-picker": {"blob_picker_gpu", "auto_blob_picker_gpu"},
    "job-extract-from-micrographs": {"extract_micrographs_multi", "extract_micrographs_cpu_parallel",
                                     "downsample_particles", "restack_particles"},
    "job-global-ctf-refinement": {"ctf_refine_global", "exposure_groups"},
    "job-heterogeneous-refinement": {"hetero_refine", "hetero_reconstruct_new", "hetero_reconstruct"},
    "job-inspect-picks": {"inspect_picks_v2", "inspect_simple"},
    "job-local-ctf-refinement": {"ctf_refine_local"},
    "job-local-refinement": {"new_local_refine", "naive_local_refine", "particle_subtract", "volume_tools"},
    "job-manually-curate-exposures": {"curate_exposures_v2", "curate_exposures"},
    "job-micrograph-denoiser": {"denoise_train"},
    "job-micrograph-junk-detector": {"junk_detector_v1"},
    "job-non-uniform-refinement": {"nonuniform_refine_new", "nonuniform_refine"},
    "job-orientation-diagnostics": {"orientation_diagnostics"},
    "job-rebalance-orientations": {"rebalance_3D"},
    "job-reference-based-motion-correction": {"reference_motion_correction"},
    "job-remove-duplicate-particles": {"remove_duplicate_particles"},
    "job-sharpening-tools": {"sharpen", "volume_tools"},
    "job-subset-particles-by-statistic": {"subset_particles"},
    "job-template-picker": {"template_picker_gpu", "create_templates"},
    "job-topaz": {"topaz_train", "topaz_cross_validation", "topaz_extract", "topaz_denoise"},
    "job-validation-fsc": {"validation"},
    # External tools: no CryoSPARC job type of their own; helpers only.
    "job-chimerax": set(), "job-cryodrgn": set(), "job-cryofilter": set(), "job-cryolo": set(),
    "job-phenix": set(), "job-relion": set(),
}

ENFORCE = True   # recorded in site.yaml (isolation.specialist_scope) and D8


class ScopeDenied(Exception):
    pass


def check_create(run: R.Run, caller: str | None, jtype: str) -> None:
    from .broker import Denied
    if not ENFORCE or run.arm != "arm3" or not caller or not caller.startswith("job-"):
        return
    allowed = JOB_EXPERT_TYPES.get(caller)
    if allowed is None:          # an unknown job-* name: refuse rather than guess
        raise Denied(f"unknown job expert {caller!r}; only the roster's job experts are scoped")
    if jtype in allowed or jtype in HELPERS:
        return
    own = ", ".join(sorted(allowed)) or "none (this tool has no CryoSPARC job type)"
    raise Denied(f"this specialist ({caller}) may only create its own job types ({own}) plus helpers "
                 f"(imports, External jobs); {jtype} belongs to another specialist: report back to the lead")
