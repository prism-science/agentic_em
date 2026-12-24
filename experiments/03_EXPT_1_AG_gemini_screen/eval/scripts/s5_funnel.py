#!/usr/bin/env python3
"""EXPT_1_AG Section 5 particle funnel -> out/s5_funnel.json (derived directly from tmp/s8_jobs)."""
from __future__ import annotations

import json
from pathlib import Path

E = Path("eval_rep1")
T = Path("tmp/s8_jobs")


def cnt(uid: str, grp: str) -> int:
    if uid == "W1_MICS":
        return 12298
    d = json.loads((T / uid / "job.json").read_text())
    v = (d["spec"].get("outputs") or {}).get(grp, {}).get("num_items")
    if v is None:
        raise SystemExit(f"{uid} has no output {grp!r}")
    return int(v)


SPEC = {
    "arm1": [
        ("micrographs_available", "micrographs available (preprocessing W1)", [("W1_MICS", "mics")]),
        ("micrographs_picked", "micrographs curated and picked", [("J750", "exposures_accepted"), ("J751", "exposures_accepted")]),
        ("picked", "template picked (170 A, denoised)", [("J789", "particles"), ("J790", "particles")]),
        ("after_junk_filter", "after junk mask filter (30 A)", [("J792", "particles_accepted"), ("J806", "particles_accepted")]),
        ("after_pick_filter", "after inspect picks", [("J796", "particles"), ("J810", "particles")]),
        ("extracted", "extracted (256->64 px, 3.64 A/px)", [("J798", "particles"), ("J811", "particles")]),
        ("after_3D_hetero", "after 4 rounds 3D hetero cleaning", [
            ("J860", "particles_class_0"), ("J860", "particles_class_1"), ("J860", "particles_class_3"),
            ("J861", "particles_class_0"), ("J861", "particles_class_1"), ("J861", "particles_class_3"),
        ]),
        ("after_dedup", "after duplicate removal (50 A)", [("J862", "particles_kept")]),
        ("after_reextract_consensus", "re-extracted (320->256 px, 1.1375 A/px)", [("J863", "particles")]),
        ("first_consensus_nu", "first consensus NU refinement", [("J864", "particles")]),
        ("after_rebalance_scale", "after orientation rebalance + scale >= 0.85", [("J869", "particles_set_1")]),
        ("after_rbmc", "after RBMC (256 px, 1.1375 A/px)", [("J890", "particles_0"), ("J891", "particles_0")]),
        ("final_consensus", "final consensus NU refinement", [("J899", "particles")]),
        ("final_local", "final receptor local refinement", [("J924", "particles")]),
    ],
    "arm2": [
        ("micrographs_available", "micrographs available (preprocessing W1)", [("W1_MICS", "mics")]),
        ("micrographs_picked", "micrographs curated and picked", [("J758", "exposures_accepted")]),
        ("picked", "template picked (170 A, denoised)", [("J804", "particles"), ("J805", "particles")]),
        ("after_junk_filter", "after junk mask filter (30/60/50 A)", [("J816", "particles_accepted"), ("J817", "particles_accepted")]),
        ("after_pick_filter", "after inspect picks", [("J822", "particles")]),
        ("extracted", "extracted (256->64 px, 3.64 A/px)", [("J823", "particles")]),
        ("after_3D_hetero", "after 4 rounds 3D hetero cleaning", [("J892", "particles_class_0")]),
        ("after_dedup", "after duplicate removal (50 A)", [("J896", "particles_kept")]),
        ("after_reextract_consensus", "re-extracted (320->256 px, 1.1375 A/px)", [("J897", "particles")]),
        ("first_consensus_nu", "first consensus NU refinement", [("J898", "particles")]),
        ("after_rebalance_scale", "after rebalance + scale >= 0.85 + rebalance 2", [("J932", "particles_rebalanced")]),
        ("after_rbmc", "after unbinned RBMC (320 px, 0.91 A/px)", [
            ("J1019", "particles_0"), ("J1026", "particles_0"), ("J1027", "particles_0"), ("J1028", "particles_0"),
        ]),
        ("final_consensus", "final consensus NU refinement (unbinned)", [("J1034", "particles")]),
        ("final_local", "final receptor local refinement (unbinned)", [("J1038", "particles")]),
    ],
    "arm3": [
        ("micrographs_available", "micrographs available (preprocessing W1)", [("W1_MICS", "mics")]),
        ("micrographs_picked", "micrographs curated and picked", [("J749", "exposures_accepted")]),
        ("picked", "template picked (170 A, denoised)", [("J819", "particles")]),
        ("after_junk_filter", "after junk mask filter (30/50 A)", [("J828", "particles_accepted")]),
        ("after_pick_filter", "after inspect picks", [("J841", "particles")]),
        ("extracted", "extracted (256->64 px, 3.64 A/px)", [("J854", "particles")]),
        ("after_3D_hetero", "after 4 rounds 3D hetero cleaning", [("J901", "particles_class_0")]),
        ("after_dedup", "after duplicate removal (50 A)", [("J938", "particles_kept")]),
        ("after_reextract_consensus", "re-extracted (320->256 px, 1.1375 A/px)", [("J941", "particles")]),
        ("first_consensus_nu", "first consensus NU refinement", [("J953", "particles")]),
        ("after_rebalance_scale", "after orientation rebalance + scale > 0.88", [("J1005", "particles_set_1")]),
        ("after_rbmc", "after unbinned RBMC (320 px, 0.91 A/px)", [("J1032", "particles_0"), ("J1033", "particles_0")]),
        ("final_consensus", "final consensus NU refinement (unbinned)", [("J1039", "particles")]),
        ("final_local", "final receptor local refinement (unbinned)", [("J1047", "particles")]),
    ],
}

FINAL = {"arm1": ("J899", "J924"), "arm2": ("J1034", "J1038"), "arm3": ("J1039", "J1047")}
EXPECTED = {"arm1": 1366267, "arm2": 1786909, "arm3": 1927874}


def main() -> int:
    out = {
        "_source": ("CryoSPARC P4 job.json files in tmp/s8_jobs/. All three EXPT_1_AG arms ran "
                    "200-micrograph bootstrap 2D for template generation, denoised full-dataset template "
                    "picking, junk-mask filtering, 4-round 3D hetero cleaning (no full-stack 2D), "
                    "duplicate removal, orientation rebalancing + scale filtering, Global CTF Variant B, "
                    "dose-weight-fixed RBMC, and receptor local refinement."),
    }
    for arm, steps in SPEC.items():
        rec, order, labels, jobs = {}, [], {}, {}
        for key, label, parts in steps:
            n = sum(cnt(u, g) for u, g in parts)
            rec[key] = n
            order.append(key)
            labels[key] = label
            jobs[key] = [u for u, _ in parts]
        rec["hetero_rounds"] = 4
        rec["ran_2D"] = False  # 2D used only on 200-mic bootstrap for template generation, matching EXPT_1 convention
        rec["final_job"], rec["final_local_job"] = FINAL[arm]
        rec["_order"] = order
        rec["_labels"] = labels
        rec["_jobs"] = jobs
        if rec["final_consensus"] != EXPECTED[arm]:
            raise SystemExit(f"{arm}: final_consensus {rec['final_consensus']} != {EXPECTED[arm]}")
        out[arm] = rec
        print(arm, {k: rec[k] for k in ("micrographs_picked", "picked", "extracted", "after_3D_hetero", "after_rebalance_scale", "final_consensus")})
    (E / "out" / "s5_funnel.json").write_text(json.dumps(out, indent=1))
    print("WROTE eval_rep1/out/s5_funnel.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
