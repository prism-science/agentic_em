#!/usr/bin/env python3
"""EXPT_2 Section 5 funnel: assemble out/s5_funnel.json from the traced lineage.

EXPT_1 printed the lineage with scripts/s5_lineage.py and wrote out/s5_funnel.json from it by hand.
Here the same reading is written down as a spec -- for each funnel step, which job.json output group(s)
to sum -- so every number in the table is derived from the cached job.json files and can be re-checked.
The lineage those specs were read off is scripts/s5_lineage.py (work/s5_lineage_J*.txt).

The EXPT_2 pipelines are NOT the same shape as EXPT_1's, so the step list is per arm:
  * arm1: blob picks -> inspect -> extract -> 2 rounds heterogeneous refinement -> re-extract -> NU
          -> reference-based motion correction (2 sessions) -> final NU.  No 2D classification.
  * arm2: template picks -> inspect -> extract -> TWO rounds of 2D classification -> re-extract full
          size -> 2 rounds heterogeneous refinement -> intersect -> NU -> global+local CTF refinement
          -> NU -> plus a "rescue" branch that recovers 2D-rejected particles through its own
          heterogeneous refinement -> merge -> final NU.  arm2 is the only arm that ran 2D.
  * arm3: blob picks -> inspect -> extract -> 3 rounds heterogeneous refinement -> re-extract -> NU
          -> reference-based motion correction (2 exposure groups) -> final NU.  No 2D classification.
Steps EXPT_1 had and EXPT_2 has nowhere (explicit duplicate removal, orientation rebalancing,
per-particle scale filtering) are simply absent, not zero.

In:  work/s5_jobs/<uid>.json (scripts/s5_lineage.py)
Out: out/s5_funnel.json

Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/s5_funnel.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from s5_lineage import cnt, job                              # noqa: E402  (shared job.json reader/cache)

E = Path("eval_rep1")

# micrographs the three arms shared, from preprocessing W1 (patch motion correction)
MICS = [("J3", "micrographs"), ("J4", "micrographs")]

# (step key, label, [(job uid, output group), ...]) in pipeline order
SPEC: dict[str, list] = {
    "arm1": [
        ("micrographs_available", "micrographs available (preprocessing W1)", MICS),
        ("micrographs_picked", "micrographs kept by exposure curation and picked", [("J424", "micrographs")]),
        ("picked", "picked (blob picker 100-150 A)", [("J424", "particles")]),
        ("after_pick_filter", "after pick inspection (NCC > 0.4, power 650-1500)", [("J431", "particles")]),
        ("extracted", "extracted (256 -> 128 px, 1.82 A/px)", [("J434", "particles")]),
        ("after_3D_hetero", "after heterogeneous refinement against decoys", [("J452", "particles_class_0"), ("J452", "particles_class_1")]),
        ("after_reextract_consensus", "re-extracted at the refinement box (256 -> 208, 1.12 A/px)", [("J459", "particles")]),
        ("first_consensus_nu", "first consensus NU refinement", [("J464", "particles")]),
        ("after_rbmc", "after reference-based motion correction (2 sessions)", [("J501", "particles_0"), ("J502", "particles_0")]),
        ("final_consensus", "final consensus NU refinement", [("J513", "particles")]),
        ("final_local", "final local refinement", [("J483", "particles")]),
    ],
    "arm2": [
        ("micrographs_available", "micrographs available (preprocessing W1)", MICS),
        ("micrographs_picked", "micrographs kept by exposure curation and picked", [("J425", "exposures_accepted")]),
        ("picked", "picked (template picker, 140 A)", [("J436", "particles")]),
        ("after_pick_filter", "after pick inspection (NCC > 0.42, power 600-1600)", [("J444", "particles")]),
        ("extracted", "extracted (288 -> 96 px, 2.73 A/px)", [("J445", "particles")]),
        ("after_2D", "after two rounds of 2D classification", [("J456", "particles_selected")]),
        ("after_reextract_full", "re-extracted full size (288 px, 0.91 A/px)", [("J457", "particles")]),
        ("after_3D_hetero", "after heterogeneous refinement against decoys", [("J470", "particles_class_0"), ("J470", "particles_class_1")]),
        ("after_hetero_intersect", "intersection of the full-size re-extraction with the 3D-clean set", [("J477", "intersect")]),
        ("first_consensus_nu", "first consensus NU refinement", [("J478", "particles")]),
        ("after_ctf_refine_nu", "NU after global + local CTF refinement", [("J486", "particles")]),
        ("rescued_added", "rescued 2D-rejected particles, re-extracted", [("J506", "particles")]),
        ("after_merge", "merged clean + rescued, global + local CTF refined", [("J510", "particles")]),
        ("final_consensus", "final consensus NU refinement", [("J511", "particles")]),
        ("final_local", "final local refinement", [("J545", "particles")]),
    ],
    # arm3 = arm3_rep3 from 2026-12-08. rep3's pipeline is NOT rep1's: it picks on two halves in
    # parallel (J677/J678), cleans with THREE rounds of decoy heterogeneous refinement before the
    # consensus and a FOURTH after it (J731), and polishes per SESSION rather than per exposure group.
    # Traced with scripts/s5_lineage.py J743 (-> work/s5_lineage_J743.txt).
    "arm3": [
        ("micrographs_available", "micrographs available (preprocessing W1)", MICS),
        ("micrographs_picked", "micrographs kept by exposure curation and picked", [("J675", "exposures_accepted")]),
        ("picked", "picked (blob picker 90-150 A, two halves in parallel)", [("J677", "particles"), ("J678", "particles")]),
        ("after_pick_filter", "after pick inspection (NCC >= 0.35, power 450-1500)", [("J679", "particles")]),
        ("extracted", "extracted (256 -> 64 px, 3.64 A/px)", [("J680", "particles")]),
        ("after_3D_hetero", "after three rounds of heterogeneous refinement against decoys", [("J720", "particles_class_0"), ("J720", "particles_class_1")]),
        ("after_reextract_consensus", "re-extracted at the refinement box (256 -> 192, 1.2133 A/px)", [("J721", "particles")]),
        ("first_consensus_nu", "first consensus NU refinement", [("J722", "particles")]),
        # J731 and the RBMC pair are PARALLEL branches off J722, not a sequence: RBMC polished the
        # whole consensus stack while J731 cleaned it, and the two converge at J742, which keeps the
        # polished particles that are also in J731's two good classes. Listing them in series would
        # make the funnel non-monotonic (RBMC 1,902,458 > J731 1,732,353) and misread as particles
        # being gained.
        ("after_rbmc", "reference-based motion correction of the whole consensus stack (2 sessions)", [("J738", "particles_0"), ("J732", "particles_0")]),
        ("after_hetero_round4", "fourth decoy heterogeneous refinement (parallel branch off J722)", [("J731", "particles_class_0"), ("J731", "particles_class_1")]),
        ("after_polish_intersect", "polished particles kept by the fourth heterogeneous refinement", [("J742", "polished")]),
        ("final_consensus", "final consensus NU refinement", [("J743", "particles")]),
        ("final_local", "final local refinement (RUN BUT DROPPED by the arm)", [("J726", "particles")]),
    ],
}

HETERO_ROUNDS = {"arm1": 2, "arm2": 2, "arm3": 4}        # rounds on the main (non-rescue) branch
RAN_2D = {"arm1": False, "arm2": True, "arm3": False}
FINAL = {"arm1": ("J513", "J483"), "arm2": ("J511", "J545"), "arm3": ("J743", "J726")}
EXPECTED = {"arm1": 782079, "arm2": 866832, "arm3": 1727781}


def main() -> int:
    out: dict = {
        "_source": ("CryoSPARC P4 job.json files, read read-only from the master into work/s5_jobs/ "
                    "and traced by scripts/s5_lineage.py from each arm's final consensus job; the "
                    "step -> output-group mapping is scripts/s5_funnel.py SPEC. arm2 is the only arm "
                    "that ran 2D classification; arm1 and arm3 cleaned their picks with heterogeneous "
                    "refinement against decoy volumes only. No arm used explicit duplicate removal, "
                    "orientation rebalancing or a per-particle scale filter."),
    }
    for arm, steps in SPEC.items():
        rec: dict = {}
        order = []
        labels = {}
        jobs = {}
        for key, label, parts in steps:
            n = 0
            for u, g in parts:
                v = cnt(job(u), g)
                if v is None:
                    raise SystemExit(f"{arm}/{key}: {u} has no output group {g!r}")
                n += int(v)
            rec[key] = n
            order.append(key)
            labels[key] = label
            jobs[key] = [u for u, _ in parts]
        rec["hetero_rounds"] = HETERO_ROUNDS[arm]
        rec["ran_2D"] = RAN_2D[arm]
        rec["final_job"], rec["final_local_job"] = FINAL[arm]
        rec["_order"] = order
        rec["_labels"] = labels
        rec["_jobs"] = jobs
        if rec["final_consensus"] != EXPECTED[arm]:
            raise SystemExit(f"{arm}: final consensus {rec['final_consensus']} != expected {EXPECTED[arm]}")
        out[arm] = rec
        print(arm, {k: rec[k] for k in order}, flush=True)
    json.dump(out, open(E / "out" / "s5_funnel.json", "w"), indent=1)
    print("WROTE out/s5_funnel.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
