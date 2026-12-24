"""Section A — masked, phase-randomisation-corrected FSC (bit-identical to EXPT_1 / EXPT_2 / EXPT_1_AG / EXPT_MON)."""
import json
import os
import numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy import ndimage

E = os.environ["EVAL_DIR"]
CORE = os.path.dirname(os.path.abspath(__file__))
exec(open(f"{CORE}/maplist.py").read())


def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x


mdl = one(run(session, f"open {MODEL}"))
AT = mdl.atoms.filter(mdl.atoms.element_names != "H")


def load(path, flip, mpos):
    v = one(run(session, f"open {path}"))
    if flip:
        vf = one(run(session, f"volume flip #{v.id_string} axis z"))
        run(session, f"close #{v.id_string}")
        v = vf
    if mpos is not None:
        v.position = Place(matrix=np.array(mpos)).inverse()
    return v


def cross(fq, c, thr, start):
    for k in range(max(start, 1), len(c)):
        if c[k] < thr:
            t = (c[k - 1] - thr) / (c[k - 1] - c[k] + 1e-12)
            return float(1 / (fq[k - 1] + t * (fq[k] - fq[k - 1])))
    return float(1 / fq[-1])


prev_path = f"{E}/out/fsc_check.json"
by_key = {r["key"]: r for r in json.load(open(prev_path))} if os.path.exists(prev_path) else {}

for key, st_, arm, job, h1, h2, flip, mpos in MAPS:
    if key in by_key:
        print(f"FSCCHK SKIP {key} (cached)", flush=True)
        continue
    v1, v2 = load(h1, flip, mpos), load(h2, flip, mpos)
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
        raise SystemExit(f"{arm} {job} ({st_}): only {ij.shape[0]} model atoms inside box")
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

    r = {"key": key, "set": st_, "arm": arm, "job": job, "px_A": stn, "box": N, "nyquist_A": 2 * stn,
         "flipped": bool(flip), "mask_voxels_eq": float(fm.sum()), "k0_shell": k0, "k0_A": float(1 / fq[k0]),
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
    by_key[key] = r
    print(f"FSCCHK {st_:9s} {key:24s} unmask={r['unmasked_0143']:.3f} mask={r['masked_uncorr_0143']:.3f} "
          f"corr_dip={r['corrected_0143_dip_rule']:.3f} corr_nodip={r['corrected_0143_no_dip_rule']:.3f} "
          f"corr_05={r['corrected_05']:.3f} noise={r['noise_fsc_at_corrected_0143']:+.4f}", flush=True)
    run(session, f"close #{v1.id_string},{v2.id_string}")

ordered = [by_key[m[0]] for m in MAPS if m[0] in by_key]
json.dump(ordered, open(prev_path, "w"), indent=0)
print(f"WROTE {prev_path} ({len(ordered)} maps)")
