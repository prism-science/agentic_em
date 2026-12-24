"""EXPT_2 Section 6 — rigid-body pose of each arm's CLAIMED REGION in each of its class volumes.

This is the measurement that test 1 is blocked on: "the two classes with the most different pose in the
claimed region" (out/section6_criteria.md §4) cannot be named until it is made. It also supplies the
rotation used by test 2 (>= 1 deg between the two extremes) and the per-class motion coordinate used by
test 5.

Method, from EXPT_1's s6_claimB_fit.py with the region and the reference body generalised:
  * the class volume is placed in the 7S8L model frame with the arm's claim-frame pose (out/s6_poses.json);
  * two copies of 7S8L start from that frame. One is rigidly fitted on the REFERENCE body, the other on
    the CLAIMED REGION;
  * the region's pose relative to the reference is R_ref^T R_region, reported as a rotation vector in
    the model frame, in degrees.

The reference body is each arm's own framing (s6_regions.ARM_REFERENCE): the receptor TM core for
arm1's intracellular-end motion and arm2's ECL motion, the G protein for arm3's "lower receptor
relative to the G protein" -- which is EXPT_1 claim B's reference unchanged. The criteria fix the
REGION but are silent on the reference body, and the choice changes the number, so every arm is ALSO
fitted against the TM core and that is reported as a sensitivity alongside. Neither is hidden.

Fit resolution is the arm's OWN class3D_target_res (5.0 / 8.0 / 9.0 A): the class volumes carry no
information beyond it, and fitting at a finer resolution than the data would be fitting noise.

Out: out/s6_fit.json
Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s6_fit.py
"""
import glob
import json
import sys

import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy.spatial.transform import Rotation

sys.path.insert(0, "eval_rep1/scripts")
from s6_regions import ARM_REFERENCE, ARM_REGION, regions          # noqa: E402

E = "eval_rep1"
REF = "../EXPT_1/harness/eval_rep1/ref/7S8L.cif"
CJ = json.load(open(f"{E}/out/s6_claimjobs.json"))
POSES = json.load(open(f"{E}/out/s6_poses.json"))
# arm3 moved rep1 -> rep3 on 2026-12-08: its claim job J745 runs on J741 particles, which are in
# the same 192 px / 1.2133 A frame as J743.
ARM_FRAME = {"arm1": "arm1_J469", "arm2": "arm2_J545", "arm3": "arm3_J743"}

# Test 5 needs the SAME fits for the evaluator reruns, so the per-particle motion coordinate is
# comparable between the claim job and its rerun. Given as CLI args "arm:job", e.g.
#   s6_fit.py arm1:J694 arm1:J695 arm2:J697 arm2:J698
# they are fitted with that arm's region, reference body, resolution and frame, and written to
# out/s6_fit.json under the key "<arm>:<job>" so the claim-job entries are never overwritten.
# Accepts "arm:job" (that arm's own region, reference and FRAME -- used for the test-5 reruns) and
# "srcarm:tgtarm:job" for test 6, where the CLASSIFIER is srcarm's but the volumes live in tgtarm's
# particle frame. Getting that pairing backwards silently fits the right region in the wrong box.
EXTRA = [a.split(":") for a in sys.argv[1:] if ":" in a]


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


def model_regions(m):
    at = m.atoms.filter(m.atoms.element_names != "H")
    return at, regions(at.chain_ids, at.residues.numbers, at.names, at.scene_coords)


def fit_region(vol, mask_name, res, reg_cache):
    """Open a fresh 7S8L, fit the named region into vol, return (rotation, translation, corr)."""
    m = one(run(session, f"open {REF}"))
    at, reg = model_regions(m)
    sel = reg[mask_name]
    if not sel.any():
        raise SystemExit(f"region {mask_name} selected no atoms")
    m.atoms.selected = False
    at.filter(sel).selected = True
    f = run(session, f"fitmap #{m.id_string} & sel inMap #{vol.id_string} resolution {res} "
                     f"metric correlation moveWholeMolecules true")
    corr = float(one(f).correlation()) if f else None
    P = m.position.matrix
    run(session, f"close #{m.id_string}")
    return np.array(P[:, :3]), np.array(P[:, 3]), corr, int(sel.sum())


import os
out = json.load(open(f"{E}/out/s6_fit.json")) if os.path.exists(f"{E}/out/s6_fit.json") else {}
if not EXTRA:
    TARGETS = [(a, a, CJ[a]["job"], a) for a in ("arm1", "arm2", "arm3")]
else:
    TARGETS = [(p[0], p[0], p[1], f"{p[0]}:{p[1]}") if len(p) == 2
               else (p[0], p[1], p[2], f"{p[0]}on{p[1]}:{p[2]}") for p in EXTRA]
for arm, framearm, job, outkey in TARGETS:
    res = CJ[arm]["params"]["class3D_target_res"]
    pos = np.array(POSES[ARM_FRAME[framearm]]["model_pos"])   # the VOLUMES' frame
    vols = sorted(glob.glob(f"{E}/maps/s6/{job}/{job}_class_*_volume.mrc"))
    if not vols:
        print(f"{arm}: no class volumes for {job}, skipped", flush=True)
        continue
    out[outkey] = {"job": job, "classifier_arm": arm, "frame_arm": framearm,
                   "region": ARM_REGION[arm], "reference": ARM_REFERENCE[arm],
                "fit_resolution": res, "classes": {}}
    for vp in vols:
        run(session, "close")
        v = one(run(session, f"open {vp}"))
        v.position = Place(matrix=pos).inverse()                   # scene == model frame
        rec = {}
        for label, body in (("reference", ARM_REFERENCE[arm]),
                            ("region", ARM_REGION[arm]),
                            ("tm_core", "tm_core")):               # tm_core also as the sensitivity ref
            R, t, c, n = fit_region(v, body, res, None)
            rec[label] = {"body": body, "R": R.tolist(), "t": t.round(3).tolist(),
                          "corr": None if c is None else round(c, 4), "n_atoms": n}
        for ref_label in ("reference", "tm_core"):
            Rr = np.array(rec[ref_label]["R"])
            Rg = np.array(rec["region"]["R"])
            rv = Rotation.from_matrix(Rr.T @ Rg).as_rotvec(degrees=True)
            rec[f"rel_to_{ref_label}"] = {"rotvec_deg": rv.round(4).tolist(),
                                          "angle_deg": round(float(np.linalg.norm(rv)), 4)}
        k = vp.split("/")[-1]
        out[outkey]["classes"][k] = rec
        print(f"FIT {arm} {k:38} ref({rec['reference']['body']}) cc {rec['reference']['corr']}  "
              f"region({rec['region']['body']}) cc {rec['region']['corr']}  "
              f"rel {rec['rel_to_reference']['angle_deg']:.3f} deg "
              f"(tm_core ref {rec['rel_to_tm_core']['angle_deg']:.3f})", flush=True)

    # the pre-registered pick: the pair of classes whose relative poses differ most
    ks = sorted(out[outkey]["classes"])
    RV = {k: np.array(out[outkey]["classes"][k]["rel_to_reference"]["rotvec_deg"]) for k in ks}
    pairs = []
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            d = (Rotation.from_rotvec(RV[a], degrees=True).inv()
                 * Rotation.from_rotvec(RV[b], degrees=True)).magnitude()
            pairs.append((float(np.degrees(d)), a, b))
    pairs.sort(reverse=True)
    out[outkey]["most_different_pair"] = {"deg": round(pairs[0][0], 4),
                                       "classes": [pairs[0][1], pairs[0][2]],
                                       "all_pairs_deg": [[round(p[0], 4), p[1], p[2]] for p in pairs]}
    print(f"  -> {arm} most different: {pairs[0][1].split('_class_')[1][:2]} vs "
          f"{pairs[0][2].split('_class_')[1][:2]}  {pairs[0][0]:.3f} deg\n", flush=True)

json.dump(out, open(f"{E}/out/s6_fit.json", "w"), indent=1)
print(f"-> {E}/out/s6_fit.json")
