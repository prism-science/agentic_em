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


def bindings_path(run: R.Run):
    """Where this run's slot -> declared-scope bindings live (survives a gateway restart)."""
    import pathlib
    p = pathlib.Path(R.LOGS) / "scope_bindings"
    p.mkdir(parents=True, exist_ok=True, mode=0o750)
    return p / f"{run.name}.json"


def _load_bindings(run: R.Run) -> dict:
    import json
    f = bindings_path(run)
    try:
        return json.loads(f.read_text())
    except Exception:
        return {}


def _save_binding(run: R.Run, caller: str, jtype: str) -> None:
    import json
    f = bindings_path(run)
    d = _load_bindings(run)
    d[caller] = {"declared_scope": jtype, "bound_at": __import__("datetime").datetime.now(
        __import__("datetime").timezone.utc).isoformat(timespec="seconds")}
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1))
    tmp.replace(f)


def _note_unscoped(run: R.Run, caller: str | None, jtype: str) -> None:
    """Record a job created by an agent that scope does NOT constrain.

    PI 2026-12-05: the `new-job-expert` loophole is LEFT OPEN -- closing it would change what the arm can
    do, and the data say so plainly: 8 of 15 `new-job-expert` instances in rep1 created more than one job
    type, in coherent workflows (e.g. particle_subtract -> new_local_refine -> local_resolution), so
    binding them per instance would break real work mid-task.

    Instead it is MEASURED. In rep1 arm3 routed all 56 of its jobs through `new-job-expert` while its
    numbered roster was (wrongly) refused, so specialist scope was not in force for that arm at all and
    nobody noticed until the evaluation. This makes the same situation visible during the run.
    """
    import datetime
    import json
    import pathlib
    try:
        p = pathlib.Path(R.LOGS) / "unscoped_creates"
        p.mkdir(parents=True, exist_ok=True, mode=0o750)
        with (p / f"{run.name}.jsonl").open("a") as f:
            f.write(json.dumps({
                "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                "run": run.name, "arm": run.arm, "agent": caller, "job_type": jtype,
                "why": ("exempt agent" if caller in (None, "new-job-expert") else
                        "arm is not scope-enforced" if run.arm != "arm3" else "lead"),
            }) + "\n")
    except Exception:
        pass            # instrumentation must never break a run


def check_create(run: R.Run, caller: str | None, jtype: str) -> None:
    from .broker import Denied
    if not ENFORCE or run.arm != "arm3" or not caller or not caller.startswith("job-"):
        # Not scope-enforced: the lead, `new-job-expert`, and every arm2 specialist land here. No
        # behaviour change -- but record it, so "how much of this arm's work bypassed scope?" is a
        # number in the run record instead of a discovery made weeks later.
        _note_unscoped(run, caller, jtype)
        return
    allowed = JOB_EXPERT_TYPES.get(caller)

    if allowed is None:
        # NEUTRAL ROSTER SLOT (job-expert-NN). The roster is deliberately neutral -- the PI's design is that
        # the LEAD names each slot's job type in its brief, and scope is enforced against that DECLARED
        # scope, not against a name. That capture was never implemented, so in rep1 every neutral slot hit
        # this branch and was refused as "unknown job expert": all 4 create calls from job-expert-01/02 were
        # denied and arm3 routed all 56 of its jobs through `new-job-expert`, which is exempt. arm3
        # therefore ran with NO specialist scope in force, while arm2's roster worked normally.
        #
        # Fix: FIRST-USE BINDING. The first non-helper job type a slot creates becomes its declared scope;
        # every later create by that slot must match it (helpers always allowed). This enforces "stay in
        # your lane" without preselecting which types the roster covers, and it matches the agent template
        # ("keep to the same job type you were given then"). Bindings are logged per run.
        if jtype in HELPERS:
            return
        d = _load_bindings(run)
        rec = d.get(caller)
        if rec is None:
            _save_binding(run, caller, jtype)
            return
        bound = rec["declared_scope"]
        if jtype == bound:
            return
        raise Denied(f"this specialist ({caller}) was given {bound} and may only create that job type "
                     f"plus helpers (imports, External jobs); {jtype} belongs to another specialist: "
                     f"report back to the lead")
    if jtype in allowed or jtype in HELPERS:
        return
    own = ", ".join(sorted(allowed)) or "none (this tool has no CryoSPARC job type)"
    raise Denied(f"this specialist ({caller}) may only create its own job types ({own}) plus helpers "
                 f"(imports, External jobs); {jtype} belongs to another specialist: report back to the lead")
