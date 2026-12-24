"""EXPT_2 map HAND, decisive test: each arm map against the PUBLISHED map, in both hands.

Why not model-into-map: fitting 7S8L into the arm maps gives a flat landscape (top pose within 0.02 of a
placement 30-70 A away) whether the map is a raw (A+B)/2 average or CryoSPARC's FSC-filtered output
(out/fit_diag.json -- the two agree to 0.0006, so neither map construction nor filtering is the cause).
The same fit separates the published map cleanly (0.899 vs 0.542), so the method works; it is the arm maps
that a 4 A model fit cannot orient confidently.

Map-to-map is the stronger comparison and is what EXPT_1 used to settle its local maps (J288 vs J265:
CC 0.96 same hand vs 0.06 mirrored). The published map EMD-24896 has a KNOWN-correct hand (7S8L was built
into it and deposited), and every arm map comes from the same raw dataset, so the same structure is present
in both and only the hand can differ.

For each arm consensus map: rigid-body fit the arm map INTO the published map, once as delivered and once
z-flipped, and compare the correlations. A real hand difference should be large and unambiguous; anything
inside MARGIN is reported as undetermined rather than resolved.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/hand_maptomap.py
"""
import json

from chimerax.core.commands import run

E = "eval_rep1"
PUB = "../EXPT_1/harness/eval_rep1/ref/emd_24896.map"   # deposited full map, known-correct hand
MARGIN = 0.05

full = json.load(open(f"{E}/out/fullmaps.json"))
consensus = {k: v for k, v in full.items() if v["set"] == "consensus"}

out = {}
for key in sorted(consensus):
    path = consensus[key]["full"]
    for flip in (False, True):
        run(session, "close")
        run(session, f"open {PUB}")                     # #1 reference, fixed
        run(session, f"open {path}")                    # #2 arm map, moved
        mid = "2"
        if flip:
            run(session, "volume flip #2 axis z modelId 3")
            mid = "3"
            run(session, "close #2")
        # map-in-map rigid fit; global search so the answer does not depend on the starting pose
        fs = run(session, f"fitmap #{mid} inMap #1 metric correlation search 60 radius 200")
        try:
            sc = [round(float(f.correlation()), 4) for f in fs[:6]]
        except TypeError:
            sc = [round(float(fs.correlation()), 4)]
        out[f'{key}_{"flip" if flip else "orig"}'] = sc
        print("M2M", key, "flip" if flip else "orig", sc[:3], flush=True)

print("\n| arm map | vs published, as delivered | mirrored | margin | verdict |")
print("|---|---|---|---|---|")
verdict = {}
for key in sorted(consensus):
    o = out[f"{key}_orig"][0]
    f = out[f"{key}_flip"][0]
    if f > o + MARGIN:
        v = "MIRRORED (needs z-flip)"
    elif o > f + MARGIN:
        v = "correct as delivered"
    else:
        v = f"UNDETERMINED (margin {abs(o-f):.3f})"
    verdict[key] = {"vs_published_orig": o, "vs_published_flip": f,
                    "margin": round(o - f, 4), "verdict": v}
    print(f"| {key} | {o:.4f} | {f:.4f} | {o-f:+.4f} | {v} |")

json.dump({"scores": out, "verdict": verdict},
          open(f"{E}/out/hand_maptomap.json", "w"), indent=1)
