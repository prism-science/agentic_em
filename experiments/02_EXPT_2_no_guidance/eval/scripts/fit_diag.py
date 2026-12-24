"""Diagnostic: does the fit landscape flatten because of the MAP CONTENT we fit into?

The whole-complex fit separates the published map cleanly (0.899 correct vs 0.542 mirrored) but goes flat on
every arm map (0.54-0.64, top within 0.02 of the next distinct pose). Headers are identical between the
arms' delivered maps and the (A+B)/2 maps built here, so the construction is not the cause.

Remaining candidate: EXPT_1's fit3.py fits into the arm's CryoSPARC map output (FSC-filtered:
'J264_map_unsharpened.mrc', 'J265_008_volume_map.mrc'), NOT into a raw unfiltered half-map average.
A raw average carries full-band noise, which can swamp a correlation fit at resolution 4.

This fits 7S8L (whole complex) into both versions of the same two maps, in both hands, and prints the
separation each gives. No verdicts; this only chooses the fit input.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/fit_diag.py
"""
import json

from chimerax.core.commands import run

REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"
CASES = [
    ("arm1_J513_rawavg", "eval_rep1/maps/arm1_J513/full.mrc"),
    ("arm1_J513_filtered", "tmp/fitdiag/deliverables/final_map_J513/J513_unsharpened.mrc"),
    ("arm3_J553_rawavg", "eval_rep1/maps/arm3_J553/full.mrc"),
    ("arm3_J553_filtered", "tmp/fitdiag/deliverables/J553_cryosparc_original/J553_007_volume_map.mrc"),
]

out = {}
for name, path in CASES:
    for flip in (False, True):
        run(session, "close")
        run(session, f"open {REF}")
        run(session, f"open {path}")
        tid = "2"
        if flip:
            run(session, "volume flip #2 axis z modelId 3")
            tid = "3"
            run(session, "close #2")
        fs = run(session, f"fitmap #1 inMap #{tid} resolution 4 metric correlation "
                          f"moveWholeMolecules true search 60 radius 200")
        sc = [round(float(f.correlation()), 4) for f in fs[:6]]
        out[f'{name}_{"flip" if flip else "orig"}'] = sc
        print("DIAG", name, "flip" if flip else "orig", sc[:3], flush=True)

print("\n| map version | best as delivered | best mirrored | margin | separation (top vs 2nd) |")
print("|---|---|---|---|---|")
for name, _ in CASES:
    o = out[f"{name}_orig"]
    f = out[f"{name}_flip"]
    print(f"| {name} | {o[0]:.4f} | {f[0]:.4f} | {o[0]-f[0]:+.4f} | {o[0]-o[1]:+.4f} |")
json.dump(out, open("eval_rep1/out/fit_diag.json", "w"), indent=1)
