"""EXPT_2 Part 1 step 2 — map HAND. Determine the hand of every map before any analysis.

Why this runs before anything else: in EXPT_1 every map arm1 handed in was MIRRORED (EXPT_1 NOTES.md
"arm1's maps have the wrong hand"). CryoSPARC ab initio picks the hand at random and no arm checked it;
arm2/arm3 were correct by luck. A mirrored map scores normally on resolution, Q and CC but inverts any
structural statement built in it, so the hand must be measured per map, never assumed.

METHOD — copied from EXPT_1, which uses TWO different tests, not one:

  consensus maps (full complex present): global whole-complex fit of 7S8L, once as delivered and once with
      the map z-flipped (EXPT_1 scripts/fit3.py, sel='' , search 60, metric correlation).
      EXPT_1 separation: best whole-complex pose 0.83 vs next-best 0.52.

  local maps (receptor only, often signal-subtracted): do NOT global-fit. A masked map has too little
      content to orient a model, and a global fit of it returns a flat landscape. EXPT_1 instead INHERITS
      the arm's consensus hand and verifies by map-to-map correlation against that arm's consensus map, in
      both hands (EXPT_1 NOTES 2026-11-27, arm3 J288 vs J265: CC 0.96 same hand vs 0.06 mirrored).

FIRST ATTEMPT (recorded so it is not repeated): fitting `#1/R` -- the receptor chain alone -- into the
consensus maps gave a flat landscape, six placements 26-37 A apart all scoring within 0.003, and therefore
near-ties between hands (arm2_J511 0.7865 vs 0.7859). That was a fit-target error, not biology: a lone
receptor fits a full complex map (receptor + Gq + scFv16 + micelle) in many positions. Fit the WHOLE
complex for consensus maps.

Validity of the test itself is established separately by scripts/hand_control.py on the published map.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/hand_check.py
"""
import json

import numpy as np
from chimerax.core.commands import run

E = "eval_rep1"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"   # read-only reuse; same baseline as EXPT_1
MARGIN = 0.05        # below this the result is reported AMBIGUOUS, never resolved silently

full = json.load(open(f"{E}/out/fullmaps.json"))
consensus = {k: v for k, v in full.items() if v["set"] == "consensus"}
local = {k: v for k, v in full.items() if v["set"] == "local"}

fits_out, verdict = {}, {}

# ---------- 1. consensus maps: whole-complex global fit, both hands --------------------------------
for key in sorted(consensus):
    path = consensus[key]["full"]
    for flip in (False, True):
        run(session, "close")
        mdl = run(session, f"open {REF}")[0]
        run(session, f"open {path}")
        tid = "2"
        if flip:
            run(session, "volume flip #2 axis z modelId 3")
            tid = "3"
            run(session, "close #2")
        # EXPT_1 fit3.py: whole complex (no chain selection), search 60, metric correlation.
        fs = run(session, f"fitmap #1 inMap #{tid} resolution 4 metric correlation "
                          f"moveWholeMolecules true search 60 radius 200")
        ca = mdl.atoms.filter((mdl.atoms.names == "CA") & (mdl.atoms.chain_ids == "R"))
        P = []
        for f in fs[:6]:
            f.place_models(session)
            P.append(ca.scene_coords.copy())
        rms = [round(float(np.sqrt(((p - P[0]) ** 2).sum(1).mean())), 1) for p in P]
        fs[0].place_models(session)
        k = f'{key}_{"flip" if flip else "orig"}'
        fits_out[k] = {"map": path, "flip": flip,
                       "scores": [round(float(f.correlation()), 4) for f in fs[:6]],
                       "rmsd": rms, "model_pos": mdl.position.matrix.tolist()}
        print("HAND", k, fits_out[k]["scores"][:3], rms[:3], flush=True)

    o = fits_out[f"{key}_orig"]["scores"][0]
    fl = fits_out[f"{key}_flip"]["scores"][0]
    # discrimination check: the top pose must beat the next DISTINCT pose, else the landscape is flat
    sc = fits_out[f"{key}_orig"]["scores"]
    rm = fits_out[f"{key}_orig"]["rmsd"]
    nxt = next((s for s, r in zip(sc, rm) if r > 5.0), None)
    flat = nxt is not None and (sc[0] - nxt) < 0.02
    if flat:
        v = f"UNRELIABLE - flat landscape (top {sc[0]:.3f} vs distinct pose {nxt:.3f})"
    elif fl > o + MARGIN:
        v = "MIRRORED (needs z-flip)"
    elif o > fl + MARGIN:
        v = "correct as delivered"
    else:
        v = f"AMBIGUOUS (margin {abs(o-fl):.3f}) - DO NOT PROCEED"
    verdict[key] = {"set": "consensus", "orig": o, "flip": fl,
                    "next_distinct_pose": nxt, "verdict": v}
    print("VERDICT", key, v, flush=True)

# ---------- 2. local maps: inherit the arm's consensus hand, verify map-to-map ---------------------
def grid_cc(a, b):
    """Correlation of two volumes resampled onto the same grid (b onto a's grid)."""
    A = a.full_matrix().astype(np.float32)
    B = b.full_matrix().astype(np.float32)
    if A.shape != B.shape:
        return None
    A = A - A.mean()
    B = B - B.mean()
    d = float(np.sqrt((A * A).sum() * (B * B).sum()))
    return None if d == 0 else round(float((A * B).sum() / d), 4)


for key in sorted(local):
    arm = local[key]["arm"]
    cons_key = next(k for k, v in consensus.items() if v["arm"] == arm)
    run(session, "close")
    vl = run(session, f'open {local[key]["full"]}')[0]
    vc = run(session, f'open {consensus[cons_key]["full"]}')[0]
    cc_same = grid_cc(vl, vc)
    fv = run(session, "volume flip #1 axis z modelId 3")
    fv = fv[0] if isinstance(fv, (list, tuple)) else fv
    cc_flip = grid_cc(fv, vc)
    if cc_same is None or cc_flip is None:
        v = "NOT COMPARABLE - local and consensus maps are on different grids; needs resampling"
    elif cc_same > cc_flip + 0.10:
        v = f"same hand as {cons_key} (inherits its verdict)"
    elif cc_flip > cc_same + 0.10:
        v = f"OPPOSITE hand to {cons_key} - needs z-flip relative to it"
    else:
        v = f"AMBIGUOUS (CC {cc_same} vs {cc_flip}) - DO NOT PROCEED"
    verdict[key] = {"set": "local", "vs": cons_key, "cc_same_hand": cc_same,
                    "cc_mirrored": cc_flip, "verdict": v}
    print("VERDICT", key, v, f"CC {cc_same} / {cc_flip}", flush=True)

json.dump(fits_out, open(f"{E}/out/hand_check.json", "w"), indent=1)
json.dump(verdict, open(f"{E}/out/hand_verdict.json", "w"), indent=1)

print("\n| map | set | as delivered | mirrored | verdict |")
print("|---|---|---|---|---|")
for k, v in verdict.items():
    a = v.get("orig", v.get("cc_same_hand"))
    b = v.get("flip", v.get("cc_mirrored"))
    print(f"| {k} | {v['set']} | {a} | {b} | {v['verdict']} |")
