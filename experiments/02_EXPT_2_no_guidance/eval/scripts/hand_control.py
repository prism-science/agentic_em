"""POSITIVE CONTROL for hand_check.py — does the z-flip actually do anything?

hand_check.py returned near-ties between hands (arm2_J511: 0.7865 as delivered vs 0.7859 flipped, a margin of
0.0006). A mirror image should NOT fit a chiral protein as well as the correct hand -- EXPT_1's same code
separated arm1 at 0.86 flipped vs 0.46 as delivered. So before any verdict is believed, prove the test can
detect a hand at all.

Control: the PUBLISHED map EMD-24896, whose hand is known correct (7S8L was built into it and deposited).
  * as delivered  -> must fit WELL
  * z-flipped     -> must fit CLEARLY WORSE
If the flipped published map scores the same as the unflipped one, the flip is not reaching fitmap and every
verdict from hand_check.py is void.

Also reports a direct check that the flipped volume's data really is reversed along z, independent of fitmap.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/hand_control.py
"""
import json

import numpy as np
from chimerax.core.commands import run

E = "eval_rep1"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"
PUB_A = "../EXPT_1/harness/eval_rep1/ref/emd_24896_half_map_1.map"
PUB_B = "../EXPT_1/harness/eval_rep1/ref/emd_24896_half_map_2.map"
NSEARCH = 120

out = {}

# ---- 1. mechanical check: is the flipped array actually z-reversed? -------------------------------
run(session, "close")
v = run(session, f"open {PUB_A}")[0]
before = v.full_matrix().copy()
fv = run(session, "volume flip #1 axis z modelId 2")
fv = fv[0] if isinstance(fv, (list, tuple)) else fv
after = fv.full_matrix().copy()
same = bool(np.array_equal(before, after))
zrev = bool(np.array_equal(before[::-1, :, :], after))
out["flip_is_identity"] = same
out["flip_is_z_reversal"] = zrev
print(f"CONTROL flip identity={same}  z-reversal={zrev}", flush=True)

# ---- 2. functional check: published map, both hands, BOTH FIT TARGETS -----------------------------
# '/R' (receptor chain only) is what attempt 1 used and it cannot detect the hand even here, where the
# answer is known: margin +0.0095. '' (whole complex) is what EXPT_1 actually used for consensus maps.
# Running both documents the difference instead of just asserting it.
for sel, tag in (("/R", "chainR"), ("", "whole")):
    for flip in (False, True):
        run(session, "close")
        mdl = run(session, f"open {REF}")[0]
        run(session, f"open {PUB_A}")
        tid = "2"
        if flip:
            run(session, "volume flip #2 axis z modelId 3")
            tid = "3"
            run(session, "close #2")
        fits = run(session, f"fitmap #1{sel} inMap #{tid} resolution 4 metric correlation "
                            f"moveWholeMolecules true search {NSEARCH} radius 200")
        sc = [round(float(f.correlation()), 4) for f in fits[:6]]
        out[f'published_{tag}_{"flip" if flip else "orig"}'] = sc
        print(f'CONTROL published {tag} {"flip" if flip else "orig"} {sc[:3]}', flush=True)

    o = out[f"published_{tag}_orig"][0]
    f = out[f"published_{tag}_flip"][0]
    m = round(o - f, 4)
    ok = o > f + 0.05
    out[f"margin_{tag}"] = m
    out[f"verdict_{tag}"] = ("VALID - flip detectable" if ok else
                             "BROKEN - flip NOT detected on a map of known hand")
    print(f"CONTROL {tag}: orig {o:.4f} flip {f:.4f} margin {m:+.4f} -> {out[f'verdict_{tag}']}\n",
          flush=True)

out["verdict"] = ("whole-complex fit is VALID; chain-R fit is BROKEN"
                  if out.get("verdict_whole", "").startswith("VALID")
                  else "NO fit target detected the hand on the published map - escalate to the PI")
print("CONTROL OVERALL:", out["verdict"])
json.dump(out, open(f"{E}/out/hand_control.json", "w"), indent=1)
