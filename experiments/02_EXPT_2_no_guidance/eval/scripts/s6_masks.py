"""EXPT_2 Section 6 test 6 (cross-arm) — resample each arm's classification masks into the other two
arms' particle frames, via the 7S8L model frame.

Test 6 runs "the arm's own classification parameters, masks resampled into the other arms' frames, on
the other two arms' final stacks" (out/section6_criteria.md §4). The three frames are genuinely
different -- 208 px / 1.1200 A, 288 px / 0.9100 A, 192 px / 1.2133 A -- so a mask cannot simply be
reused; it has to be carried through the common model frame, which is what each arm's Section A pose
(out/s6_poses.json) provides.

EXPT_2 differences from EXPT_1's s6_masks.py:
  * NO z-flip anywhere. EXPT_1 had to flip arm1's mirrored maps in and back out again; EXPT_2's three
    arms are all correctly handed (out/hand_verdict.json, and all 19 Section 8 curve maps scored higher
    unflipped), so the flip branch is gone rather than left in with flip=False -- a dead branch here
    would be a silent trap for whoever reads this next.
  * Three source arms, not two, and each goes to both others (10 masks, not 7).
  * Frames are the CLAIM JOBS' particle frames (J469 / J545 / J743), not the delivered maps'.

CHECK: the fraction of 7S8L peptide and receptor heavy atoms inside the mask (> 0.5) is measured in the
source frame and again in the target frame after a save/reload round trip. These must agree -- that is
the whole correctness condition for the transfer, and it is recorded per mask in out/s6_masks.json
rather than eyeballed.

Out: work/s6/masks/<name>_in_<target>.mrc, out/s6_masks.json
Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s6_masks.py
"""
import json
import os

import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy import ndimage

E = "eval_rep1"
W = f"{E}/work/s6/masks"
MK = f"{E}/maps/s6/masks"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"
POSES = json.load(open(f"{E}/out/s6_poses.json"))

# frame key -> reference map that defines the particle grid
GRID = {
    "arm1_J469": f"{E}/maps/arm1_J469/J469_009_volume_map_half_A.mrc",
    "arm2_J545": f"{E}/maps/arm2_J545/J545_mapA_half_A.mrc",
    "arm3_J743": f"{E}/maps/arm3_J743/J743_map_half_A.mrc",
}
ARM_FRAME = {"arm1": "arm1_J469", "arm2": "arm2_J545", "arm3": "arm3_J743"}

# (name, file, source arm, which class_3D input it feeds)
MASKS = [
    ("arm1_J467_focus", f"{MK}/rec_v4.mrc", "arm1", "mask_focus"),
    ("arm2_J514_mask", f"{MK}/mask_receptor_soft6.mrc", "arm2", "mask"),
    ("arm2_J551_focus", f"{MK}/mask_vestibule_s-26to-6_soft4.mrc", "arm2", "mask_focus"),
    # arm3 = rep3 from 2026-12-08: its claim job J745 takes solvent mask J744 and focus mask J724,
    # both pulled from PRISM sha256-verified into work/s6_rep3/ by hand (they are the arm's own
    # imported masks, not maps, so pull_maps.py does not carry them).
    ("arm3_J744_mask", f"{E}/work/s6_rep3/mask_solv_J744.mrc", "arm3", "mask"),
    ("arm3_J724_focus", f"{E}/work/s6_rep3/mask_pocket_J724.mrc", "arm3", "mask_focus"),
]

os.makedirs(W, exist_ok=True)
mdl = run(session, f"open {REF}")[0]
AT = mdl.atoms.filter(mdl.atoms.element_names != "H")
PEP = AT.filter(AT.chain_ids == "A")
REC = AT.filter(AT.chain_ids == "R")


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


def place(path, frame):
    """Open a map and move it into the 7S8L model frame using that frame's pose."""
    v = one(run(session, f"open {path}"))
    v.position = Place(matrix=np.array(POSES[frame]["model_pos"])).inverse()
    return v


def cover(v):
    """Fraction of peptide / receptor heavy atoms inside the mask, trilinear (as Section A)."""
    m = v.full_matrix()
    o = {}
    for n, at in (("peptide", PEP), ("receptor", REC)):
        ijk = v.data.xyz_to_ijk(v.scene_position.inverse().transform_points(at.scene_coords))
        o[n] = round(float(np.mean(ndimage.map_coordinates(m, ijk[:, ::-1].T, order=1) > 0.5)), 4)
    return o


out = {}
for name, path, arm, slot in MASKS:
    src_frame = ARM_FRAME[arm]
    s = place(path, src_frame)
    out[f"{name}@{src_frame}"] = dict(cover(s), slot=slot, source=True,
                                      grid=[int(x) for x in s.data.size] + [round(float(s.data.step[0]), 4)])
    for tgt_arm, tgt in ARM_FRAME.items():
        if tgt_arm == arm:
            continue
        g = place(GRID[tgt], tgt)
        r = one(run(session, f"volume resample #{s.id_string} onGrid #{g.id_string}"))
        fn = f"{W}/{name}_in_{tgt}.mrc"
        run(session, f"save {fn} models #{r.id_string}")
        run(session, f"close #{r.id_string},{g.id_string}")
        chk = place(fn, tgt)                       # reload: the check must survive the round trip
        c = cover(chk)
        out[f"{name}@{tgt}"] = dict(c, slot=slot, source=False, file=fn,
                                    grid=[int(x) for x in chk.data.size] + [round(float(chk.data.step[0]), 4)])
        run(session, f"close #{chk.id_string}")
        a, b = out[f"{name}@{src_frame}"], out[f"{name}@{tgt}"]
        print(f"MASK {name:18} {src_frame} -> {tgt:10} "
              f"pep {a['peptide']:.3f}->{b['peptide']:.3f}  rec {a['receptor']:.3f}->{b['receptor']:.3f}  "
              f"grid {b['grid']}", flush=True)
    run(session, f"close #{s.id_string}")

json.dump(out, open(f"{E}/out/s6_masks.json", "w"), indent=1)

# verdict: the transfer is only usable if coverage survives it
bad = []
for name, _, arm, _ in MASKS:
    a = out[f"{name}@{ARM_FRAME[arm]}"]
    for tgt_arm, tgt in ARM_FRAME.items():
        if tgt_arm == arm:
            continue
        b = out[f"{name}@{tgt}"]
        for f in ("peptide", "receptor"):
            if abs(a[f] - b[f]) > 0.05:
                bad.append(f"{name} -> {tgt}: {f} {a[f]:.3f} vs {b[f]:.3f}")
print("\n" + (f"COVERAGE MISMATCH ({len(bad)}):\n  " + "\n  ".join(bad) if bad
              else "COVERAGE OK: every transferred mask within 0.05 of its source"))
print(f"-> {E}/out/s6_masks.json")
