"""EXPT_2 figure maps — identical processing for every map, so each shows its real resolution.

Port of EXPT_1 scripts/make_figmaps.py. Recipe unchanged:
  source  : each map's two half maps, put in the 7S8L frame on one common grid
  filter  : masked-half FSC on each map's NATIVE grid (resampling first would distort the high-res
            shells) -> weight sqrt(2FSC/(1+FSC)) per shell, B = -50 A^2, zero beyond FSC 0.143, so every
            map keeps its own resolution
  FSC mask: 5 A + 6 A cosine edge around the scored atoms
  mask    : one soft display mask for all = within 6 A of any 7S8L atom, Gaussian edge sigma 2.5 A
  level   : contour enclosing 85 % of model heavy atoms ('level'), and of /R+/A ('level_site')

EXPT_2 differences, all deliberate:
  * COMMON GRID is the PUBLISHED map (0.91 A/px, 256 box) instead of EXPT_1's arm2 map. 7S8L is deposited
    in that frame, so the published grid IS the model frame -- no chicken-and-egg about which arm map
    defines the common frame, and the reference map needs no repositioning.
  * NO map is z-flipped. EXPT_1 flipped arm1's maps because they were mirrored; the PI's visual check
    (2026-12-04) found all three EXPT_2 arms correctly handed, and model-to-map CC is 0.87-0.91.
  * the map set is asymmetric: only arm2 delivered a local map, so arm1 J483 and arm3 J593 were pulled
    read-only from PRISM (PI-approved, following EXPT_1's own J288 precedent).

Sets: 'consensus' (mask around the whole model) -> viz/maps/fig_<key>.mrc + viz/figlevels.json
      'local'     (mask around receptor + peptide) -> viz/maps/figL_<key>.mrc + viz/figlevels_local.json

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script "eval_rep1/scripts/make_figmaps.py [consensus|local]"
"""
import json
import os
import sys

import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy import ndimage

import os as _os
# PRODUCED-TIER switch (PI 2026-12-05): EVAL_TIER=produced builds figure maps for the maps an arm MADE
# but did not deliver, from sp_*.json, into their own files. Unset = unchanged primary behaviour.
PFX = 'sp_' if _os.environ.get('EVAL_TIER') == 'produced' else ''
E = "eval_rep1"
V = f"{E}/viz"
MODEL = "../EXPT_1/harness/eval_rep1/viz/model/7S8L_full.cif"
B, MR, MS, INC = -50.0, 6.0, 2.5, 0.85

exec(open(f"{E}/scripts/maplist.py").read())        # MAPS, MAP_BY_KEY, REF_H, ...

SET = sys.argv[1] if len(sys.argv) > 1 else "consensus"
FPFX, LVF = ("figL_", f"{PFX}figlevels_local.json") if SET == "local" else ("fig_", f"{PFX}figlevels.json")
os.makedirs(f"{V}/maps", exist_ok=True)


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


# SRC: key -> (half A, half B, model_pos). 'ref' is the published map, already in the model frame.
SRC = {}
for key, sset, arm, job, h1, h2, flip, mpos, figkey in MAPS:
    if sset != SET:
        continue
    # key by MAP KEY in the produced tier (several maps per arm per set); by arm in the primary tier
    SRC["ref" if arm == "published" else (key if PFX else arm)] = (h1, h2, mpos)

run(session, "close")
mdl = one(run(session, f"open {MODEL}"))
# common grid = the published map's grid, in the model frame (identity position)
grid = one(run(session, f"open {E}/maps/published/full.mrc"))
grid.position = Place()
st = float(grid.data.step[0])
n = grid.full_matrix().shape

at = mdl.atoms
at = at.filter(at.element_names != "H")
if SET == "local":
    at = at.filter((at.chain_ids == "R") | (at.chain_ids == "A"))


def ijk(a):
    return np.round(grid.data.xyz_to_ijk(
        grid.scene_position.inverse().transform_points(a.scene_coords))).astype(int)


I_all = ijk(at)
sa = at.filter((at.chain_ids == "R") | (at.chain_ids == "A"))
I_site = ijk(sa)
inside = np.all((I_all >= 0) & (I_all < np.array(n[::-1])), 1)
if inside.sum() < 100:
    raise SystemExit(f"only {inside.sum()} model atoms land in the common grid -- frame is wrong")
I_all = I_all[inside]
I_site = I_site[np.all((I_site >= 0) & (I_site < np.array(n[::-1])), 1)]

seed = np.zeros(n, bool)
seed[I_all[:, 2], I_all[:, 1], I_all[:, 0]] = True
dist = ndimage.distance_transform_edt(~seed) * st
mask = ndimage.gaussian_filter((dist <= MR).astype(np.float32), MS / st)

f = [np.fft.fftfreq(k, st) for k in n[:2]] + [np.fft.rfftfreq(n[2], st)]
s = np.sqrt(f[0][:, None, None] ** 2 + f[1][None, :, None] ** 2 + f[2][None, None, :] ** 2)


def load_half(path, mpos):
    """-> (array on the common grid, native array, native step, native FSC mask)."""
    v = one(run(session, f"open {path}"))
    if mpos is not None:
        v.position = Place(matrix=np.array(mpos)).inverse()
    nat = v.full_matrix().astype(np.float64)
    stn = float(v.data.step[0])
    ij = np.round(v.data.xyz_to_ijk(
        v.scene_position.inverse().transform_points(at.scene_coords))).astype(int)
    ok = np.all((ij >= 0) & (ij < np.array(nat.shape[::-1])), 1)
    ij = ij[ok]
    sd = np.zeros(nat.shape, bool)
    sd[ij[:, 2], ij[:, 1], ij[:, 0]] = True
    d = ndimage.distance_transform_edt(~sd) * stn
    fm = np.where(d <= 5, 1.0, np.where(d >= 11, 0.0, 0.5 * (1 + np.cos(np.pi * (d - 5) / 6))))
    r = one(run(session, f"volume resample #{v.id_string} onGrid #{grid.id_string}"))
    a = r.full_matrix().astype(np.float64)
    run(session, f"close #{v.id_string},{r.id_string}")
    return a, nat, stn, fm


def native_fsc(n1, n2, stn, fm):
    N = n1.shape[0]
    fr = [np.fft.fftfreq(N, stn), np.fft.fftfreq(N, stn), np.fft.rfftfreq(N, stn)]
    r = np.sqrt(fr[0][:, None, None] ** 2 + fr[1][None, :, None] ** 2 + fr[2][None, None, :] ** 2)
    shn = np.minimum(np.round(r * N * stn).astype(int), N // 2)
    ns = N // 2 + 1

    def fs(x, y):
        X, Y = np.fft.rfftn(x), np.fft.rfftn(y)
        num = np.bincount(shn.ravel(), (X * Y.conj()).real.ravel(), ns)
        den = np.sqrt(np.bincount(shn.ravel(), (abs(X) ** 2).ravel(), ns)
                      * np.bincount(shn.ravel(), (abs(Y) ** 2).ravel(), ns))
        q = num / np.maximum(den, 1e-30)
        q[0] = 1
        return q

    fu = fs(n1, n2)
    k0 = int(np.argmax(fu[1:] < 0.8)) + 1
    rng = np.random.default_rng(0)

    def rp(x):
        X = np.fft.rfftn(x)
        hi = shn >= k0
        X[hi] = abs(X[hi]) * np.exp(2j * np.pi * rng.random(int(hi.sum())))
        return np.fft.irfftn(X, s=x.shape)

    ft = fs(n1 * fm, n2 * fm)
    fn = fs(rp(n1) * fm, rp(n2) * fm)
    c = ft.copy()
    c[k0 + 2:] = (ft[k0 + 2:] - fn[k0 + 2:]) / np.maximum(1 - fn[k0 + 2:], 1e-6)
    return np.arange(ns) / (N * stn), np.clip(c, 0, 1), k0


out = {}
for key, (h1, h2, mpos) in SRC.items():
    (A1, N1, stn, fm), (A2, N2, _, _) = load_half(h1, mpos), load_half(h2, mpos)
    U1, U2 = np.fft.rfftn(A1), np.fft.rfftn(A2)
    fq, fsc, k0 = native_fsc(N1, N2, stn, fm)
    ks = k0 + 6
    kc = ks + int(np.argmax(fsc[ks:] < 0.143)) if (fsc[ks:] < 0.143).any() else len(fsc) - 1
    res = 1 / fq[kc]
    wn = np.sqrt(2 * fsc / (1 + fsc))
    wn[kc:] = 0
    wgrid = np.interp(s, fq, wn, right=0.0)
    filt = wgrid * np.exp(-B * s ** 2 / 4)
    m = np.fft.irfftn((U1 + U2) / 2 * filt, s=n) * mask
    lev = float(np.quantile(m[I_all[:, 2], I_all[:, 1], I_all[:, 0]], 1 - INC))
    lev_site = float(np.quantile(m[I_site[:, 2], I_site[:, 1], I_site[:, 0]], 1 - INC))
    c = one(run(session, f"volume copy #{grid.id_string}"))
    c.full_matrix()[:] = m.astype(np.float32)
    c.data.values_changed()
    run(session, f"save {V}/maps/{FPFX}{key}.mrc models #{c.id_string}")
    run(session, f"close #{c.id_string}")
    out[key] = {"level": lev, "level_site": lev_site, "fsc0143_A": round(res, 2),
                "px_A": stn, "halves": [h1, h2], "flipped": False}
    print("FIGMAP", key, f"res {res:.2f} A  level {lev:.4g}  site {lev_site:.4g}", flush=True)

out["_processing"] = (f"set {SET}: masked-half FSC weighting, B {B}, cut at FSC 0.143; mask {MR} A + "
                      f"sigma {MS} A around 7S8L; levels enclose {INC:.0%} of heavy atoms; common grid "
                      f"= published map ({st:.4f} A/px, box {n[0]}); no map z-flipped")
json.dump(out, open(f"{V}/{LVF}", "w"), indent=1)
print(f"\n-> {V}/{LVF}")
