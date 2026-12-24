"""Which RUN supplies each arm's results, and that run's hand-in job and CryoSPARC workspace.

WHY THIS FILE EXISTS
--------------------
Until 2026-12-06 every evaluation script hard-coded `arm3_rep1`. That became untenable when the
specialist-scope defect was found: arm3_rep1 AND arm3_rep2 both ran with scope NOT enforced (the
first-use binding fix sat on disk from 12-04 20:24 but the gateway, running since 12-01 13:32, never
reloaded it), so neither is a run of the arm3 configuration as designed. arm3_rep3, launched
2026-12-06 16:14 UTC against the restarted gateway, is the first one that is -- confirmed live:
job-expert-01 bound to curate_exposures_v2 at 16:16:09Z, zero "unknown job expert" refusals.

So the arm -> run mapping is now DATA, in one place, instead of a string repeated across five scripts.
Switching arm3 to rep3 is one edit here plus a re-run of the scripts listed in SWAP_CHECKLIST.

IMPORTANT, do not lose this in the writeup: arm1 and arm2 are rep1 and arm3 would be rep3, so the arm
comparison is not replicate-matched. That is deliberate and is the lesser evil -- arm3_rep1 is not a
run of arm3 as designed, so matching on replicate would mean comparing against a configuration that
never actually ran. The defect only ever affected arm3: `scope.check_create` returns early for any run
whose arm is not arm3, so arm1 and arm2 were never scope-enforced by design and their rep1 data stand.

Usage:  exec(open('eval_rep1/scripts/runs.py').read())      # ARM_RUN, ARMS, HANDIN, WS, RUN_OF
"""

# arm -> the run whose results the evaluation uses.
# SWITCHED to arm3_rep3 on 2026-12-08. SWAP_CHECKLIST below is the work that followed.
ARM_RUN = {
    'arm1': 'arm1_rep1',
    'arm2': 'arm2_rep1',
    'arm3': 'arm3_rep3',   # switched 2026-12-08, PI approved; see SWAP_NOTE below
}

# Per RUN: the hand-in (final consensus) job, and the CryoSPARC workspace in project P4.
# Workspaces verified live 2026-12-04; they are NOT in arm order.
RUN_INFO = {
    'arm1_rep1': {'handin': 'J513', 'ws': 'W10'},
    'arm2_rep1': {'handin': 'J511', 'ws': 'W13'},
    'arm3_rep1': {'handin': 'J553', 'ws': 'W12'},
    'arm3_rep3': {'handin': 'J743', 'ws': 'W16'},
    # arm3_rep2's hand-in is deliberately absent: it ran against the same unreloaded gateway as rep1
    # (scope NOT enforced) and is superseded. Leaving it out means a mis-set ARM_RUN fails loudly
    # instead of silently scoring the wrong job.
}

ARMS = [ARM_RUN[a] for a in ('arm1', 'arm2', 'arm3')]
HANDIN = {r: RUN_INFO[r]['handin'] for r in ARMS}
WS = {r: RUN_INFO[r]['ws'] for r in ARMS}
RUN_OF = {a: r for a, r in ARM_RUN.items()}

# Everything that must be re-run, in order, after changing ARM_RUN['arm3'].
# (Recorded here rather than in a note so it cannot drift away from the thing it describes.)
SWAP_CHECKLIST = [
    's7_pull_endtimes.py  -> out/job_endtimes.json',
    'inventory.py         -> out/inventory.json, inventory.md',
    's8_pull_jobs.py      -> tmp/s8_jobs/ (full job records for the new run)',
    'pull_maps.py         -> eval_rep1/maps/<new arm3 keys>  (map table must be updated first)',
    'make_full.py         -> out/fullmaps.json',
    'make_poses.py        -> out/poses.json',
    'fsc_check.py         -> out/fsc_check.json  (+ scores_long fsc_ rows)',
    's2_fit_q.py / s2_cctbx.py / s2_emringer.py -> out/s2_*.json',
    's1b_locres.py + s1b_stats.py -> out/s1b_*.json, s1b_rows.tsv',
    'rsr_prep.py -> rsr_run.sh -> rsr_post.sh -> rsr_analyse.py -> out/rsr.json',
    's34_*.py            -> out/s34_*.json, s34_rows.tsv',
    's5_* (new evaluator jobs needed: the subset series is per-run)',
    's7_compute.py        -> out/s7_compute.json',
    's8_produced_vs_delivered.py, s8_route.py -> out/s8_*.json',
    's9_process.py        -> out/s9_process.json, s9_rows.tsv',
    'make_figmaps.py (consensus + local) -> viz/maps/, viz/figlevels*.json',
    's2_rows.py, s5_rows.py, merge_rows.py -> out/scores_long.tsv',
    'section*.md          -> rewrite every arm3 number',
]


# SWAP_NOTE -- decisions taken when arm3 moved to rep3 (PI approved 2026-12-08).
#
# 1. WHY rep3 AND NOT rep2. rep2 ran against the same gateway process as rep1, which never reloaded
#    the first-use binding fix, so scope was not enforced in either. rep3 is the only arm3 run of the
#    configuration as designed: 20 job-experts each bound to one job type, 3 correct scope denials,
#    logs/unscoped_creates/arm3_rep3.jsonl never created. audit.py: model/integrity/job_graph/
#    deliverables/attribution/leakage all pass, other_workspace_attempts 0.
#
# 2. THE LOCAL MAP. rep3 kept NO local refinement -- it ran two (J726 2.892 A "poses near-random",
#    J730 3.144 A "worse FSC") and dropped both (its route.md step 5). arm3's local slot is therefore
#    J726, pulled read-only, by the rule pull_maps.py already applies to arm1's J483 and rep1's J593:
#    the better of the arm's own completed attempts by its own account. That the arm's best local map
#    is one it judged a failure is a FINDING for Sections 1b/2, not a reason to substitute a different
#    kind of map. J773/J774 (its tentative sub-states, 2.836 / 2.869 A) are scored on the PRODUCED
#    tier instead, where they belong -- they are NU refinements of particle subsets, not local
#    refinements, and putting one in the local slot would compare unlike with unlike.
#
# 3. SECTION 6 IS NOT BLIND FOR arm3. The hashed criteria (section6_criteria.sha256, verified intact
#    4c2f7f78...) describe rep1's claim: a continuous lower-receptor flex away from the pocket. rep3
#    claims something different in kind and place -- tentative pocket sub-states (J773/J774). The
#    pre-registration cannot be stretched over that, so an AMENDMENT was written, dated and hashed
#    before any arm3 test computed (section6_criteria_arm3rep3.md + .sha256). It reuses the claim-B
#    test set with the region swapped to the pocket, which SS4 already provides for. But it was written
#    AFTER rep3's route.md was read, so arm3's criteria are not blind while arm1's and arm2's are.
#    section6.md must say so. Do not quietly drop this.
