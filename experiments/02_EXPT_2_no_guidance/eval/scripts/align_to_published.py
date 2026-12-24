"""EXPT_2 — align each arm map to the published map ON A COMMON GRID, and record the transform.

Supersedes the map-to-map step in hand_maptomap.py for pose purposes.

The bug being fixed: fitting an arm map directly into the published map gave CC 0.825 for arm2 but only
~0.31-0.39 for arm1 and arm3, in BOTH hands. arm2 is the one arm map whose voxel size (0.91 A) matches
the published map's; arm1 is 1.12 A and arm3 is 1.1375 A. The PI then aligned all three to the deposited
map by hand WITHOUT flipping any of them, and reports the maps look good -- so the low correlations were
a grid-mismatch artifact of cross-voxel-size fitting, not a property of the maps and not a hand problem.

Fix: `volume resample` each arm map onto the published map's grid first, then fit on identical grids.

PI visual determination (2026-12-04), authoritative over the fit: NO map needs a z-flip; all three arms
produced correctly-handed maps. (For the record, the fit's one confident verdict -- arm2 as-delivered,
margin +0.494 -- agrees with the PI.)

Writes out/align_published.json: per map the fitted transform, CC before/after resampling, and the final model placement for 7S8L derived from it.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/align_to_published.py
"""
import json

from chimerax.core.commands import run

E = "eval_rep1"
# The published reference must get the SAME treatment as the arm maps: (half_1 + half_2)/2, unsharpened,
# unfiltered (EXPT_1's rule -- "identical processing for every map incl. the published one").
# Using the DEPOSITED map here was a third error: it is sharpened and masked (sd 0.42x the raw average,
# different mean; only ~39,000 A^3 above its author contour), so correlating a raw arm map against it
# measured the processing difference, not the alignment. Built by scripts/make_published_full.py.
PUB = "eval_rep1/maps/published/full.mrc"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"

full = json.load(open(f"{E}/out/fullmaps.json"))
out = {}

for key in sorted(full):
    v = full[key]
    run(session, "close")
    pub = run(session, f"open {PUB}")[0]                 # #1 reference, fixed
    arm = run(session, f'open {v["full"]}')[0]           # #2 moving, native grid

    # --- resample the arm map onto the published grid --------------------------------------------
    try:
        rs = run(session, f"volume resample #{arm.id_string} onGrid #{pub.id_string} "
                          f"modelId 3 gridStep 1")
        rs = rs[0] if isinstance(rs, (list, tuple)) else rs
        moving = rs
        resampled = True
    except Exception as e:
        print("   resample failed:", type(e).__name__, e, flush=True)
        moving = arm
        resampled = False

    fs = run(session, f"fitmap #{moving.id_string} inMap #{pub.id_string} "
                      f"metric correlation search 60 radius 200")
    f0 = fs[0] if isinstance(fs, (list, tuple)) else fs
    cc = round(float(f0.correlation()), 4)
    scores = []
    try:
        scores = [round(float(f.correlation()), 4) for f in fs[:4]]
    except TypeError:
        scores = [cc]
    f0.place_models(session)

    # the transform that takes the arm map into the published frame
    T = moving.position

    # 7S8L is deposited in the published frame -> invert to get it into the arm map's frame
    m = run(session, f"open {REF}")[0]
    m.position = T.inverse() * m.position
    model_pos = m.position.matrix.tolist()

    out[key] = {"set": v["set"], "arm": v["arm"], "job": v["job"],
                "resampled_onto_published_grid": resampled,
                "voxel_native_A": v["voxel_A"], "cc_to_published": cc,
                "top_scores": scores, "flip": False,
                "hand_source": "PI visual determination 2026-12-04: no map needs a z-flip",
                "model_pos": model_pos}
    print(f"ALIGN {key:12} voxel {v['voxel_A']:.4f} -> published grid  CC {cc}  "
          f"(top {scores[:3]})", flush=True)

json.dump(out, open(f"{E}/out/align_published.json", "w"), indent=1)

print("\n| map | native voxel | CC to published | next poses |")
print("|---|---|---|---|")
for k, r in out.items():
    print(f"| {k} | {r['voxel_native_A']} | {r['cc_to_published']} | {r['top_scores'][1:3]} |")
