# EXPT_2 Sections 3 (anisotropy) and 4 (noise) from the half maps of the 8 maps in maplist.py (published reference
# included). Port of EXPT_1 scripts/s34_maps.py -- the METHOD is identical, so the two experiments stay comparable.
#
# Same frame, model, mask and FSC conventions as Section A (fsc_check.py): native grid; mask = 7S8L heavy atoms
# (whole model for the consensus set, /R+/A for the local set) 5 A + 6 A cosine edge; phase randomisation beyond the
# shell where the unmasked FSC first drops below 0.8 (k0), correction from k0+2.
#
# Section 3 (directional / conical FSC, Tan et al. 2017; CryoSPARC orientation diagnostics settings):
#   cones of 20 deg half-angle around 3072 directions (Fibonacci, one hemisphere; Friedel pairs pooled).
#   Each Fourier voxel is binned to its nearest of 6144 full-sphere directions; a cone = all bins within 20 deg of the axis
#   or its antipode. Per cone: masked FSC and phase-randomisation-corrected FSC (global k0).
#   - directional resolution d(u) = masked UNCORRECTED cone FSC 0.143 crossing (searched from 10 A); best / worst /
#     5th-95th pct. The per-cone phase-randomisation-corrected crossing is still computed and stored
#     (corrected_dir_p05/p95_0143, d143_corrected_per_axis) but is NOT used: EXPT_1 rejected it because the
#     corrected cones pile up at the first allowed shell k0+2. That decision is kept here unchanged.
#   - sphericity (Tan 2017): surface r(u) = 1/d(u) at the 0.5 crossing (and 0.143); sphericity = pi^(1/3) (6V)^(2/3) / A.
#   - cFAR (CryoSPARC): min over cones of area under masked cone FSC / area under masked global FSC, 0 to Nyquist.
#   - peptide window: same directional analysis inside a soft mask around the peptide (/A heavy atoms, 8 A + 6 A edge).
#   - smearing check: density-weighted second-moment tensor of (h1+h2)/2 within 1.6 A of each heavy atom (map low-passed
#     to 3.0 A), normalised per atom and averaged over the peptide and the TM bundle. Elongation = sqrt(l1/l3); the long
#     axis is compared with the worst FSC direction.
#   Directions are reported in the 7S8L model frame (each map is placed by its model pose, as in Section A).
# Section 4 (noise): noise map = (h1-h2)/2. SD inside the mask (d <= 5 A from atoms) and in solvent (d >= 20 A from
#   atoms, inside a sphere of radius 0.45 x box). SNR = mean of (h1+h2)/2 at heavy-atom centres (trilinear) / solvent
#   noise SD (also / in-mask noise SD), whole scored complex and peptide. Raw native grid and both maps low-passed to a
#   common 3.0 A (removes the pixel-size dependence of per-voxel noise).
#
# EXPT_2 differences from EXPT_1, all recorded:
#   * NO map is z-flipped (EXPT_1 z-flipped arm1's mirrored maps). maplist.py carries flip=False for every map;
#     the flip branch below is kept only so the code stays line-for-line comparable with EXPT_1's.
#   * the model is read read-only from EXPT_1's viz/ tree (MODEL in maplist.py): same deposited 7S8L coordinates.
#   * poses come from out/poses.json via maplist.py (validated global fits + local refinement, CC 0.87-0.91).
#
# Out: out/s34_maps.json (curves trimmed). Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s34_maps.py
import json, sys, numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree, ConvexHull
from chimerax.core.commands import run
from chimerax.geometry import Place
E = 'eval_rep1'
exec(open(f'{E}/scripts/maplist.py').read())
ONLY = [a for a in sys.argv[1:]]
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
CONE = 20.0; NB = 6144
def fib(n):
    i = np.arange(n) + 0.5; z = 1 - 2 * i / n; r = np.sqrt(1 - z * z); p = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([r * np.cos(p), r * np.sin(p), z], 1)
B = fib(NB); AX = B[B[:, 2] > 0]                                  # 3072 cone axes (hemisphere), 6144 bins
ADJ = (np.abs(AX @ B.T) >= np.cos(np.radians(CONE))).astype(np.float64)
TRI = ConvexHull(np.vstack([AX, -AX])).simplices
def sphericity(r):                                               # r per axis; mirrored for Friedel symmetry
    P = np.vstack([AX, -AX]) * np.concatenate([r, r])[:, None]
    a, b, c = P[TRI[:, 0]], P[TRI[:, 1]], P[TRI[:, 2]]
    V = np.abs(np.einsum('ij,ij->i', a, np.cross(b, c))).sum() / 6; A = np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2
    return float(np.pi ** (1 / 3) * (6 * V) ** (2 / 3) / A)
def load(path, flip, mpos):
    v = run(session, f'open {path}')[0]
    if flip:                                                      # EXPT_2: never taken (no map is mirrored)
        f = run(session, f'volume flip #{v.id_string} axis z'); f = f[0] if isinstance(f, list) else f
        run(session, f'close #{v.id_string}'); v = f
    if mpos is not None: v.position = Place(matrix=np.array(mpos)).inverse()
    return v
def cross(fq, c, thr, start):
    for k in range(max(start, 1), len(c)):
        if c[k] < thr:
            t = (c[k - 1] - thr) / (c[k - 1] - c[k] + 1e-12); return float(1 / (fq[k - 1] + t * (fq[k] - fq[k - 1])))
    return float(1 / fq[-1])
mdl = run(session, f'open {MODEL}')[0]
AT = mdl.atoms.filter(mdl.atoms.element_names != 'H')
rn = AT.residues.numbers; ch = AT.chain_ids
IS_TM = (ch == 'R') & np.any([(rn >= a) & (rn <= b) for a, b in TM], 0); IS_PEP = ch == 'A'
res = {}
for key, st_, arm, job, h1, h2, flip, mpos, _fig in MAPS:
    if ONLY and key not in ONLY: continue
    v1, v2 = load(h1, flip, mpos), load(h2, flip, mpos)
    a, b = v1.full_matrix().astype(np.float64), v2.full_matrix().astype(np.float64); stn = float(v1.data.step[0]); N = a.shape[0]
    scored = np.ones(len(AT), bool) if st_ == 'consensus' else (ch == 'R') | (ch == 'A')
    xyz = v1.data.xyz_to_ijk(v1.scene_position.inverse().transform_points(AT.scene_coords))      # (i,j,k) = (x,y,z) index
    zyx = xyz[:, ::-1].T
    def dist_from(sel):
        ij = np.round(xyz[sel]).astype(int); ok = np.all((ij >= 0) & (ij < N), 1); ij = ij[ok]
        s = np.zeros(a.shape, bool); s[ij[:, 2], ij[:, 1], ij[:, 0]] = True
        return ndimage.distance_transform_edt(~s) * stn
    def soft(d, r0, w): return np.where(d <= r0, 1.0, np.where(d >= r0 + w, 0.0, 0.5 * (1 + np.cos(np.pi * (d - r0) / w))))
    d_all = dist_from(scored); fm = soft(d_all, 5, 6)
    fr = [np.fft.fftfreq(N, stn), np.fft.fftfreq(N, stn), np.fft.rfftfreq(N, stn)]       # axes (z, y, x)
    FZ, FY, FX = np.meshgrid(fr[0], fr[1], fr[2], indexing='ij'); FR = np.sqrt(FX ** 2 + FY ** 2 + FZ ** 2)
    shn = np.minimum(np.round(FR * N * stn).astype(int), N // 2); ns = N // 2 + 1; fq = np.arange(ns) / (N * stn)
    # direction of every Fourier voxel, map frame -> model frame
    U = np.stack([FX, FY, FZ], -1).reshape(-1, 3) / np.maximum(FR.reshape(-1, 1), 1e-12)
    Rm = v1.scene_position.matrix[:, :3]; U = U @ Rm.T
    del FX, FY, FZ
    _, binn = cKDTree(B).query(U, workers=-1); del U
    idx = binn.astype(np.int64) * ns + shn.ravel(); del binn
    rng = np.random.default_rng(0)
    def fsc(X, Y):
        num = np.bincount(shn.ravel(), (X * Y.conj()).real.ravel(), ns)
        den = np.sqrt(np.bincount(shn.ravel(), (abs(X) ** 2).ravel(), ns) * np.bincount(shn.ravel(), (abs(Y) ** 2).ravel(), ns))
        q = num / np.maximum(den, 1e-30); q[0] = 1; return q
    def cone(X, Y):                                               # (3072, ns) cone FSC
        S = [np.bincount(idx, w.ravel(), NB * ns).reshape(NB, ns) for w in ((X * Y.conj()).real, abs(X) ** 2, abs(Y) ** 2)]
        C = [ADJ @ s for s in S]; q = C[0] / np.maximum(np.sqrt(C[1] * C[2]), 1e-30); q[:, 0] = 1; return q
    A_, B_ = np.fft.rfftn(a), np.fft.rfftn(b)
    fu = fsc(A_, B_); k0 = int(np.argmax(fu[1:] < 0.8)) + 1
    def rp(X):
        X = X.copy(); hi = shn >= k0; X[hi] = abs(X[hi]) * np.exp(2j * np.pi * rng.random(int(hi.sum()))); return np.fft.irfftn(X, s=a.shape)
    ar, br = rp(A_), rp(B_)
    def directional(mask, tag):
        Xm, Ym = np.fft.rfftn(a * mask), np.fft.rfftn(b * mask); Xn, Yn = np.fft.rfftn(ar * mask), np.fft.rfftn(br * mask)
        gt, gn = fsc(Xm, Ym), fsc(Xn, Yn); gc = gt.copy(); gc[k0 + 2:] = (gt[k0 + 2:] - gn[k0 + 2:]) / np.maximum(1 - gn[k0 + 2:], 1e-6)
        ct, cn = cone(Xm, Ym), cone(Xn, Yn); cc = ct.copy()
        cc[:, k0 + 2:] = (ct[:, k0 + 2:] - cn[:, k0 + 2:]) / np.maximum(1 - cn[:, k0 + 2:], 1e-6)
        s10 = int(np.ceil(N * stn / 10))                                # crossings searched from 10 A (empty low-res cones)
        d143 = np.array([cross(fq, c, 0.143, s10) for c in ct]); d05 = np.array([cross(fq, c, 0.5, s10) for c in ct])
        d143c = np.array([cross(fq, c, 0.143, k0 + 2) for c in cc])
        far = np.trapz(np.clip(ct, 0, 1), fq, axis=1) / np.trapz(np.clip(gt, 0, 1), fq)
        o = {'global_corrected_0143': cross(fq, gc, 0.143, k0 + 2), 'global_masked_0143': cross(fq, gt, 0.143, s10),
             'global_masked_05': cross(fq, gt, 0.5, s10),
             'dir_best_0143': float(d143.min()), 'dir_worst_0143': float(d143.max()),
             'dir_p05_0143': float(np.percentile(d143, 5)), 'dir_p95_0143': float(np.percentile(d143, 95)),
             'dir_median_0143': float(np.median(d143)), 'dir_best_05': float(d05.min()), 'dir_worst_05': float(d05.max()),
             'dir_p05_05': float(np.percentile(d05, 5)), 'dir_p95_05': float(np.percentile(d05, 95)),
             'sphericity_05': sphericity(1 / d05), 'sphericity_0143': sphericity(1 / d143),
             'corrected_dir_p05_0143': float(np.percentile(d143c, 5)), 'corrected_dir_p95_0143': float(np.percentile(d143c, 95)),
             'cfar': float(far.min()), 'cfar_axis': AX[int(far.argmin())].round(3).tolist(),
             'worst_axis': AX[int(d143.argmax())].round(3).tolist(), 'best_axis': AX[int(d143.argmin())].round(3).tolist(),
             'worst_axis_05': AX[int(d05.argmax())].round(3).tolist(),
             'nyquist_A': 2 * stn, 'frac_dirs_at_nyquist_0143': float(np.mean(d143 <= 2 * stn + 1e-3)),
             'd143_per_axis': d143.round(3).tolist(), 'd05_per_axis': d05.round(3).tolist(), 'd143_corrected_per_axis': d143c.round(3).tolist(),
             'far_per_axis': far.round(4).tolist()}
        print('DIR', key, tag, ' '.join(f'{k}={o[k]:.3f}' for k in ('global_corrected_0143', 'global_masked_0143', 'dir_best_0143', 'dir_worst_0143', 'dir_p05_0143', 'dir_p95_0143', 'dir_p05_05', 'dir_p95_05', 'sphericity_05', 'sphericity_0143', 'cfar')), flush=True)
        return o, d143
    r = {'set': st_, 'arm': arm, 'job': job, 'px_A': stn, 'box': N, 'k0_A': float(1 / fq[k0])}
    r['dir_mask'], d143 = directional(fm, 'mask')
    d_pep = dist_from(scored & IS_PEP); r['dir_peptide'], _ = directional(soft(d_pep, 8, 6), 'peptide')
    # Section 4: noise
    avg, noi = (a + b) / 2, (a - b) / 2
    cen = (N - 1) / 2; zz, yy, xx = np.ogrid[:N, :N, :N]
    insph = (zz - cen) ** 2 + (yy - cen) ** 2 + (xx - cen) ** 2 <= (0.45 * N) ** 2
    d_any = d_all if st_ == 'consensus' else dist_from(np.ones(len(AT), bool))      # solvent = far from ANY model atom
    inm, solv = d_all <= 5, (d_any >= 20) & insph
    lp = np.clip((1 / 3.0 + 1 / 30 - FR) / (1 / 30), 0, 1); lp = 0.5 - 0.5 * np.cos(np.pi * lp)     # cosine edge 3.33 -> 3.0 A
    nz = {}
    for tag, m_avg, m_noi in (('native', avg, noi), ('lp3A', np.fft.irfftn(np.fft.rfftn(avg) * lp, s=a.shape), np.fft.irfftn(np.fft.rfftn(noi) * lp, s=a.shape))):
        sd_m, sd_s = float(m_noi[inm].std()), float(m_noi[solv].std())
        val = ndimage.map_coordinates(m_avg, zyx, order=1)
        o = {'noise_sd_mask': sd_m, 'noise_sd_solvent': sd_s, 'noise_ratio_mask_over_solvent': sd_m / sd_s,
             'avg_map_sd_solvent': float(m_avg[solv].std())}
        for reg, sel in (('complex', scored), ('peptide', scored & IS_PEP), ('tm_bundle', scored & IS_TM)):
            o[f'snr_{reg}_solvent'] = float(val[sel].mean() / sd_s); o[f'snr_{reg}_mask'] = float(val[sel].mean() / sd_m)
        nz[tag] = o
        print('NOISE', key, tag, ' '.join(f'{k}={v:.3f}' for k, v in o.items()), flush=True)
        if tag == 'lp3A': avg_lp = m_avg
    r['noise'] = nz
    # smearing: per-atom density-weighted second moment within 1.6 A, on the 3 A low-passed average map
    g = np.arange(-1.6, 1.61, 0.4); G = np.stack(np.meshgrid(g, g, g, indexing='ij'), -1).reshape(-1, 3); G = G[np.linalg.norm(G, axis=1) <= 1.6]
    def tensor(sel):
        P = xyz[sel]; T = np.zeros((3, 3)); n = 0
        for i0 in range(0, len(P), 2000):
            Q = P[i0:i0 + 2000, None, :] + G[None] / stn                        # (n, g, 3) index coords (x,y,z)
            w = np.clip(ndimage.map_coordinates(avg_lp, Q[..., ::-1].reshape(-1, 3).T, order=1).reshape(Q.shape[:2]), 0, None)
            M = np.einsum('ng,gi,gj->nij', w, G, G); tr = np.trace(M, axis1=1, axis2=2)
            ok = tr > 0; T += (M[ok] / tr[ok, None, None]).sum(0); n += int(ok.sum())
        T /= max(n, 1); Tm = Rm @ T @ Rm.T                                      # to model frame
        lam, vec = np.linalg.eigh(Tm)
        return {'n_atoms': n, 'elongation': float(np.sqrt(lam[2] / lam[0])), 'eig': lam.round(5).tolist(), 'long_axis': vec[:, 2].round(3).tolist()}
    sm = {'peptide': tensor(scored & IS_PEP), 'tm_bundle': tensor(scored & IS_TM)}
    for kk in ('dir_mask', 'dir_peptide'):
        w = np.array(r[kk]['worst_axis'])
        for reg in sm: sm[reg][f'angle_long_axis_to_{kk}_worst_deg'] = float(np.degrees(np.arccos(min(1, abs(w @ np.array(sm[reg]['long_axis']))))))
    r['smearing'] = sm
    print('SMEAR', key, json.dumps(sm), flush=True)
    r['cone_axes'] = 'Fibonacci hemisphere, 3072 axes, model frame (regenerate with fib(6144)[z>0])'
    r['curve_freq'] = fq.round(5).tolist()
    r['half_maps'] = [h1, h2]
    res[key] = r
    run(session, f'close #{v1.id_string},{v2.id_string}')
    json.dump(res, open(f'{E}/out/s34_maps{"_" + "_".join(ONLY) if ONLY else ""}.json', 'w'))
print('WROTE', len(res))
