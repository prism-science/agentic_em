"""EXPT_2 Section A — masked, phase-randomisation-corrected FSC for every map.

Port of EXPT_1 scripts/fsc_check.py. Method identical, so the two experiments stay comparable:
  * each map on its NATIVE grid, raw half maps, no filtering or sharpening
  * one fixed soft mask built from 7S8L placed by out/poses.json: 5 A dilation + 6 A cosine edge,
    whole model for the consensus set, /R + /A (receptor + peptide) for the local set
  * phase randomisation beyond the shell where the UNMASKED FSC first drops below 0.8 (k0), independent
    random phases per half; correction applied from k0+2 (RELION convention)
  * crossings linearly interpolated between shells; no crossing -> Nyquist
  * the dip rule is reported both ways (search from k0+6 and from k0+2); EXPT_1 found it inert

EXPT_2 differences, all recorded:
  * NO map is z-flipped. PI visual determination 2026-12-04: all three arms produced correctly-handed
    maps (EXPT_1's arm1 did not). The model-to-map CCs of 0.87-0.91 in out/poses.json confirm it --
    a mirrored map cannot fit a chiral model that well.
  * the published map appears in both sets, as in EXPT_1, built as (half_1 + half_2)/2 for the full map
    but scored here from its own two half maps like every other map.
  * poses come from out/poses.json (validated global map-to-published fits, then local refinement).

Model reused read-only from EXPT_1: viz/model/7S8L_full.cif (same baseline, same deposited coordinates).

Out: out/fsc_check.json, rows appended to out/scores_long.tsv.

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script eval_rep1/scripts/fsc_check.py
"""
import json
import os

import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy import ndimage

import os as _os
# EXPT_2 PRODUCED-TIER switch (PI 2026-12-05). EVAL_TIER=produced scores the three maps an arm
# MADE but did not deliver, reading/writing sp_*.json. Unset (the default) is byte-for-byte the
# primary behaviour: same inputs, same outputs, same numbers.
PFX = 'sp_' if _os.environ.get('EVAL_TIER') == 'produced' else ''
E = "eval_rep1"
MODEL = "../EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif"
REF_H = "../EXPT_1/harness/eval_rep1/ref/emd_24896_half_map_"

full = json.load(open(f"{E}/out/{PFX}fullmaps.json"))
poses = json.load(open(f"{E}/out/{PFX}poses.json"))
mapsrec = json.load(open(f"{E}/out/maps.json"))


def halves(key):
    """The two half maps of a scoring-set entry, in A/B order."""
    import re
    d = f"{E}/maps/{key}"
    fs = mapsrec[key]["files"]
    a = [f for f in fs if re.search(r"half[_-]?A", f, re.I)]
    b = [f for f in fs if re.search(r"half[_-]?B", f, re.I)]
    pick = lambda c: [x for x in c if "_volume_map_half_" in x][0] if len(c) > 1 else c[0]
    return f"{d}/{pick(a)}", f"{d}/{pick(b)}"


MAPS = []
for st in ("consensus", "local"):
    MAPS.append((st, "published", "EMD-24896", REF_H + "1.map", REF_H + "2.map", None))
    for key in sorted(k for k, v in full.items() if v["set"] == st):
        h1, h2 = halves(key)
        MAPS.append((st, full[key]["arm"], full[key]["job"], h1, h2, poses[key]["model_pos"]))

mdl = run(session, f"open {MODEL}")[0]
AT = mdl.atoms.filter(mdl.atoms.element_names != "H")


def load(path, mpos):
    v = run(session, f"open {path}")[0]
    if mpos is not None:
        v.position = Place(matrix=np.array(mpos)).inverse()
    return v


def cross(fq, c, thr, start):
    for k in range(max(start, 1), len(c)):
        if c[k] < thr:
            t = (c[k - 1] - thr) / (c[k - 1] - c[k] + 1e-12)
            return float(1 / (fq[k - 1] + t * (fq[k] - fq[k - 1])))
    return float(1 / fq[-1])


res, rows = [], []
for st_, arm, job, h1, h2, mpos in MAPS:
    v1, v2 = load(h1, mpos), load(h2, mpos)
    a = v1.full_matrix().astype(np.float64)
    b = v2.full_matrix().astype(np.float64)
    stn = float(v1.data.step[0])
    N = a.shape[0]
    at = AT if st_ == "consensus" else AT.filter((AT.chain_ids == "R") | (AT.chain_ids == "A"))
    ij = np.round(v1.data.xyz_to_ijk(
        v1.scene_position.inverse().transform_points(at.scene_coords))).astype(int)
    ok = np.all((ij >= 0) & (ij < N), 1)
    ij = ij[ok]
    if ij.shape[0] < 100:
        raise SystemExit(f"{arm} {job} ({st_}): only {ij.shape[0]} model atoms land inside the box -- "
                         f"the pose is wrong, refusing to build a mask from it")
    sd = np.zeros(a.shape, bool)
    sd[ij[:, 2], ij[:, 1], ij[:, 0]] = True
    d = ndimage.distance_transform_edt(~sd) * stn
    fm = np.where(d <= 5, 1.0, np.where(d >= 11, 0.0, 0.5 * (1 + np.cos(np.pi * (d - 5) / 6))))

    fr = [np.fft.fftfreq(N, stn), np.fft.fftfreq(N, stn), np.fft.rfftfreq(N, stn)]
    shn = np.minimum(np.round(np.sqrt(fr[0][:, None, None] ** 2 + fr[1][None, :, None] ** 2
                                      + fr[2][None, None, :] ** 2) * N * stn).astype(int), N // 2)
    ns = N // 2 + 1
    fq = np.arange(ns) / (N * stn)

    def fsc(x, y):
        X, Y = np.fft.rfftn(x), np.fft.rfftn(y)
        num = np.bincount(shn.ravel(), (X * Y.conj()).real.ravel(), ns)
        den = np.sqrt(np.bincount(shn.ravel(), (abs(X) ** 2).ravel(), ns)
                      * np.bincount(shn.ravel(), (abs(Y) ** 2).ravel(), ns))
        q = num / np.maximum(den, 1e-30)
        q[0] = 1
        return q

    fu = fsc(a, b)
    k0 = int(np.argmax(fu[1:] < 0.8)) + 1
    rng = np.random.default_rng(0)

    def rp(x):
        X = np.fft.rfftn(x)
        hi = shn >= k0
        X[hi] = abs(X[hi]) * np.exp(2j * np.pi * rng.random(int(hi.sum())))
        return np.fft.irfftn(X, s=x.shape)

    ft = fsc(a * fm, b * fm)
    fn = fsc(rp(a) * fm, rp(b) * fm)
    fc = ft.copy()
    fc[k0 + 2:] = (ft[k0 + 2:] - fn[k0 + 2:]) / np.maximum(1 - fn[k0 + 2:], 1e-6)

    r = {"set": st_, "arm": arm, "job": job, "px_A": stn, "box": N, "nyquist_A": 2 * stn,
         "mask_voxels_eq": float(fm.sum()), "k0_shell": k0, "k0_A": float(1 / fq[k0]),
         "model_atoms_in_box": int(ij.shape[0]),
         "unmasked_0143": cross(fq, fu, 0.143, 1),
         "masked_uncorr_0143": cross(fq, ft, 0.143, 1),
         "masked_uncorr_05": cross(fq, ft, 0.5, 1),
         "corrected_0143_dip_rule": cross(fq, fc, 0.143, k0 + 6),
         "corrected_0143_no_dip_rule": cross(fq, fc, 0.143, k0 + 2),
         "corrected_05": cross(fq, fc, 0.5, 1)}
    kc = int(np.argmin(abs(1 / np.maximum(fq, 1e-9) - r["corrected_0143_dip_rule"])))
    r["noise_fsc_at_corrected_0143"] = float(fn[kc])
    r["curves"] = {"freq": fq.round(5).tolist(), "unmasked": fu.round(4).tolist(),
                   "masked": ft.round(4).tolist(), "phase_rand": fn.round(4).tolist(),
                   "corrected": fc.round(4).tolist()}
    res.append(r)
    print("FSCCHK", st_, arm, job,
          " ".join(f"{k}={r[k]:.3f}" for k in
                   ("unmasked_0143", "masked_uncorr_0143", "corrected_0143_dip_rule",
                    "corrected_0143_no_dip_rule", "noise_fsc_at_corrected_0143")), flush=True)

    meth = (f'native grid {stn:.4f} A/px; mask 7S8L '
            f'{"whole model" if st_ == "consensus" else "/R+/A"} 5 A + 6 A cosine; '
            f'phase rand beyond unmasked FSC<0.8 (k0={k0}), correction from k0+2; no z-flip')
    for k in ("unmasked_0143", "masked_uncorr_0143", "masked_uncorr_05",
              "corrected_0143_dip_rule", "corrected_0143_no_dip_rule", "corrected_05",
              "noise_fsc_at_corrected_0143"):
        extra = ("; 0.143 search from k0+6" if k.endswith("dip_rule") and "no_" not in k
                 else "; 0.143 search from k0+2" if "no_dip" in k else "")
        rows.append([arm, "1", f"{job} ({st_})", f"fsc_{k}", f"{r[k]:.4f}", meth + extra,
                     f"{h1} ; {h2}"])
    run(session, f"close #{v1.id_string},{v2.id_string}")

json.dump(res, open(f"{E}/out/{PFX}fsc_check.json", "w"), indent=0)

# the produced tier must NOT touch the primary scores table
L = f"{E}/out/scores_long.tsv"
if PFX:
    print(f"\n{len(res)} produced-tier maps scored -> {E}/out/{PFX}fsc_check.json "
          f"({len(rows)} rows NOT appended to scores_long.tsv)")
    raise SystemExit(0)
old = [] if not os.path.exists(L) else [l for l in open(L).read().splitlines()[1:]
                                        if "\tfsc_" not in l]
with open(L, "w") as f:
    f.write("arm\treplicate\tmap_job\tmetric\tvalue\tmethod\tsource_file\n")
    for l in old:
        f.write(l + "\n")
    for r_ in rows:
        f.write("\t".join(r_) + "\n")
print(f"\n{len(res)} maps scored; {len(rows)} rows -> {L}")
