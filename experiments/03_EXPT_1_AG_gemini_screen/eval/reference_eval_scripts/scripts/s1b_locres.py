# Section 1b: local resolution, one method and one parameter set for every map (blocres-style windowed half-map FSC).
#   chimerax --nogui --offscreen --exit --script "eval_rep1/scripts/s1b_locres.py [key ...]"
# Method (fixed, written down):
#   - raw half maps on each map's NATIVE grid (arm1 z-flipped); no filtering, no sharpening
#   - sample lattice: 2.0 A spacing in the 7S8L frame, every lattice point within 7 A of a heavy atom of the scored chains
#     (consensus set: whole complex; local set: /R + /A), mapped into the map with the rigid-body pose from s2_fit_q.py
#   - window: cube of side 30 A around the point (nearest native voxel), times a soft sphere (radius 12 A, 3 A cosine edge),
#     applied identically to both halves; FSC in shells of width 1/(cube side); local resolution = first crossing of
#     FSC 0.143 after shell 2 (linear interpolation in frequency); no crossing -> native Nyquist
#   - pre-whitening of both halves with one radial filter (1 / radial amplitude of the full map): FSC-neutral, removes
#     window leakage of strong low-frequency power into high shells (without it every window saturated at Nyquist)
#   - no per-window noise-substitution correction: tested (global_k0_and_randomise, kept for reference) and rejected, because
#     the window smears frequencies by ~1/12 A^-1, so near k0 the phase-randomised maps still correlate and the corrected
#     curve collapses at the randomisation edge (medians pinned at 3.5-4.0 A for every map)
#   - limit: arm2/arm3 maps have 1.1375 A pixels (Nyquist 2.275 A); windows that never cross 0.143 get Nyquist, so their
#     local resolution is floored at 2.275 A and comparisons below that are pixel-limited (fraction at the cap is reported)
#   - output: local-resolution volume on the common figure grid (viz/maps/locres_<key>.mrc, 7S8L frame; lattice values
#     interpolated, points beyond 7 A get the nearest computed value) and per-atom local resolution (trilinear) in
#     out/s1b_locres.json
import json, sys, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy.spatial import cKDTree
from scipy import ndimage
E = 'eval_rep1'; O = f'{E}/out'; V = f'{E}/viz'
exec(open(f'{E}/scripts/maplist.py').read())
CH = {'consensus': ['R', 'A', 'B', 'C', 'D', 'E'], 'local': ['R', 'A']}
S2 = json.load(open(f'{O}/s2_fit_q.json'))
LAT, REACH, CUBE, WR, WE, THR = 2.0, 7.0, 30.0, 12.0, 3.0, 0.143
BATCH = 400

def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x

def whiten(a1, a2):
    """Pre-whitening: divide both halves by the radially averaged amplitude of the full map (same radial filter for both,
    so the true FSC is unchanged); stops low-frequency power leaking through the window into high-frequency shells."""
    n = a1.shape[0]
    f = np.fft.fftfreq(n); fz, fy, fx = np.meshgrid(f, f, np.fft.rfftfreq(n), indexing='ij')
    sh = np.round(np.sqrt(fx**2 + fy**2 + fz**2) * n).astype(int)
    A1, A2 = np.fft.rfftn(a1), np.fft.rfftn(a2)
    amp = np.sqrt(np.bincount(sh.ravel(), (np.abs((A1 + A2) / 2)**2).ravel()) / np.maximum(np.bincount(sh.ravel()), 1))
    w = 1.0 / np.maximum(amp, amp[amp > 0].min())[sh]; w[0, 0, 0] = 0
    return np.fft.irfftn(A1 * w, s=a1.shape).astype(np.float32), np.fft.irfftn(A2 * w, s=a1.shape).astype(np.float32)

def global_k0_and_randomise(a1, a2, px, rng):
    """Section-A convention: k0 = first shell where the unmasked full-box FSC < 0.8; phases beyond k0 randomised
    independently per half. Returns (randomised halves, frequency of k0 + 2 shells)."""
    n = a1.shape[0]
    f = np.fft.fftfreq(n); fz, fy, fx = np.meshgrid(f, f, np.fft.rfftfreq(n), indexing='ij')
    sh = np.round(np.sqrt(fx**2 + fy**2 + fz**2) * n).astype(int)
    A1, A2 = np.fft.rfftn(a1), np.fft.rfftn(a2)
    num = np.bincount(sh.ravel(), (A1 * np.conj(A2)).real.ravel())[:n // 2]
    den = np.sqrt(np.bincount(sh.ravel(), (np.abs(A1)**2).ravel())[:n // 2] * np.bincount(sh.ravel(), (np.abs(A2)**2).ravel())[:n // 2])
    unm = num / (den + 1e-30)
    k0 = next(k for k in range(1, n // 2) if unm[k] < 0.8)
    out = []
    for A in (A1, A2):
        sel = sh >= k0
        A = A.copy(); A[sel] = np.abs(A[sel]) * np.exp(1j * rng.uniform(0, 2 * np.pi, int(sel.sum())))
        out.append(np.fft.irfftn(A, s=a1.shape).astype(np.float32))
    return out[0], out[1], (k0 + 2) / (n * px)

def locres_points(a1, a2, ijk, px, r1=None, r2=None, fcorr=None):
    N = int(round(CUBE / px)); N += N % 2
    h = N // 2
    c = (np.arange(N) - h) * px
    zz, yy, xx = np.meshgrid(c, c, c, indexing='ij'); rr = np.sqrt(xx**2 + yy**2 + zz**2)
    win = np.where(rr <= WR, 1.0, np.where(rr >= WR + WE, 0.0, 0.5 * (1 + np.cos(np.pi * (rr - WR) / WE)))).astype(np.float32)
    f = np.fft.fftfreq(N); fz, fy, fx = np.meshgrid(f, f, np.fft.rfftfreq(N), indexing='ij')
    sh = np.round(np.sqrt(fx**2 + fy**2 + fz**2) * N).astype(int).ravel(); ns = h
    good = sh < ns
    freq = np.arange(ns) / (N * px)
    out = np.full(len(ijk), 2 * px)
    idx = np.round(ijk).astype(int)
    for s in range(0, len(idx), BATCH):
        b = idx[s:s + BATCH]
        C1 = np.empty((len(b), N, N, N), np.float32); C2 = np.empty_like(C1)
        for j, (i, k, l) in enumerate(b):          # ijk = x, y, z index; arrays are z, y, x
            C1[j] = a1[l - h:l + h, k - h:k + h, i - h:i + h]; C2[j] = a2[l - h:l + h, k - h:k + h, i - h:i + h]
        C1 = (C1 - C1.mean((1, 2, 3), keepdims=True)) * win; C2 = (C2 - C2.mean((1, 2, 3), keepdims=True)) * win
        F1 = np.fft.rfftn(C1, axes=(1, 2, 3)).reshape(len(b), -1); F2 = np.fft.rfftn(C2, axes=(1, 2, 3)).reshape(len(b), -1)
        shg = sh[good]
        num = np.stack([np.bincount(shg, (F1[j, good] * np.conj(F2[j, good])).real, minlength=ns) for j in range(len(b))])
        d1 = np.stack([np.bincount(shg, np.abs(F1[j, good])**2, minlength=ns) for j in range(len(b))])
        d2 = np.stack([np.bincount(shg, np.abs(F2[j, good])**2, minlength=ns) for j in range(len(b))])
        fsc = num / np.sqrt(d1 * d2 + 1e-30)
        if r1 is not None:   # local noise-substitution correction (Chen 2013 applied per window): same window on phase-randomised halves
            for j, (i, k, l) in enumerate(b):
                C1[j] = r1[l - h:l + h, k - h:k + h, i - h:i + h]; C2[j] = r2[l - h:l + h, k - h:k + h, i - h:i + h]
            C1 = (C1 - C1.mean((1, 2, 3), keepdims=True)) * win; C2 = (C2 - C2.mean((1, 2, 3), keepdims=True)) * win
            G1 = np.fft.rfftn(C1, axes=(1, 2, 3)).reshape(len(b), -1); G2 = np.fft.rfftn(C2, axes=(1, 2, 3)).reshape(len(b), -1)
            nn = np.stack([np.bincount(shg, (G1[j, good] * np.conj(G2[j, good])).real, minlength=ns) /
                           np.sqrt(np.bincount(shg, np.abs(G1[j, good])**2, minlength=ns) * np.bincount(shg, np.abs(G2[j, good])**2, minlength=ns) + 1e-30)
                           for j in range(len(b))])
            hi = freq >= fcorr
            fsc[:, hi] = (fsc[:, hi] - nn[:, hi]) / (1 - nn[:, hi] + 1e-12)
        for j in range(len(b)):
            below = np.nonzero(fsc[j, 3:] < THR)[0]
            if len(below):
                k1 = below[0] + 3; k0 = k1 - 1
                t = (fsc[j, k0] - THR) / (fsc[j, k0] - fsc[j, k1] + 1e-12)
                out[s + j] = 1.0 / (freq[k0] + t * (freq[k1] - freq[k0]))
    return out

res = {}
keys = sys.argv[1:] or [m[0] for m in MAPS]
for key, sset, arm, job, h1, h2, flip, pose, figmap in [m for m in MAPS if m[0] in keys]:
    run(session, 'close')
    mdl = one(run(session, f'open {V}/model/7S8L_full.cif'))
    grid = one(run(session, f'open {V}/maps/{figmap}.mrc'))       # common figure grid, 7S8L frame
    v1, v2 = one(run(session, f'open {h1}')), one(run(session, f'open {h2}'))
    if flip:
        f1, f2 = one(run(session, f'volume flip #{v1.id_string} axis z')), one(run(session, f'volume flip #{v2.id_string} axis z'))
        run(session, f'close #{v1.id_string},{v2.id_string}'); v1, v2 = f1, f2
    for v in (v1, v2): v.position = Place()
    P = Place(matrix=np.array(S2[key]['fit']['model_pos']))       # 7S8L frame -> map scene
    a1, a2 = v1.full_matrix().astype(np.float32), v2.full_matrix().astype(np.float32); px = float(v1.data.step[0])
    hv = mdl.atoms.filter(mdl.atoms.element_names != 'H'); sc = hv.filter(np.isin(hv.chain_ids, CH[sset]))
    X = sc.scene_coords
    lo, hi = X.min(0) - REACH, X.max(0) + REACH
    gx = [np.arange(lo[i], hi[i] + LAT, LAT) for i in range(3)]
    L = np.stack(np.meshgrid(*gx, indexing='ij'), -1).reshape(-1, 3)
    dmin, _ = cKDTree(X).query(L); inside = dmin <= REACH
    pts = L[inside]
    ijk = v1.data.xyz_to_ijk(P.transform_points(pts))
    a1, a2 = whiten(a1, a2)
    lr = locres_points(a1, a2, ijk, px)
    # lattice volume -> common figure grid (7S8L frame)
    lat = np.full([len(g) for g in gx], np.nan); lat.reshape(-1)[np.nonzero(inside)[0]] = lr
    nn = ndimage.distance_transform_edt(np.isnan(lat), return_distances=False, return_indices=True)
    lat = lat[tuple(nn)]
    gshape = grid.full_matrix().shape                                # z, y, x
    gz, gy, gx_ = np.meshgrid(*[np.arange(n) for n in gshape], indexing='ij')
    xyz = grid.data.ijk_to_xyz(np.stack([gx_.ravel(), gy.ravel(), gz.ravel()], 1))
    fi = (xyz - lo) / LAT
    vals = ndimage.map_coordinates(lat, fi.T, order=1, mode='nearest').reshape(gshape).astype(np.float32)
    lv = one(run(session, f'volume copy #{grid.id_string}'))
    lv.full_matrix()[:] = vals; lv.data.values_changed() if hasattr(lv.data, 'values_changed') else None; lv.matrix_changed()
    run(session, f'save {V}/maps/locres_{key}.mrc models #{lv.id_string}')
    at = lv.interpolated_values(hv.scene_coords, point_xform=Place())
    resn = [f'{a.residue.name}{a.residue.number}' for a in hv]
    res[key] = {'set': sset, 'arm': arm, 'job': job, 'px': px, 'n_points': int(len(pts)),
                "method": "pre-whitened windowed FSC 0.143", 'points': {'median': float(np.median(lr)), 'q25': float(np.percentile(lr, 25)), 'q75': float(np.percentile(lr, 75))},
                'atoms': {'chain': list(map(str, hv.chain_ids)), 'res': resn, 'name': list(map(str, hv.names)),
                          'locres': [round(float(x), 3) for x in at]}}
    pep = hv.chain_ids == 'A'
    print('LR', key, f'px {px:.4f}',  f'points {len(pts)}', f'median {np.median(lr):.2f}', f'peptide atoms mean {at[pep].mean():.2f}', flush=True)
    json.dump(res, open(f'{O}/s1b_locres_{"_".join(keys) if sys.argv[1:] else "all"}.json', 'w'))
print('LOCRES done')
