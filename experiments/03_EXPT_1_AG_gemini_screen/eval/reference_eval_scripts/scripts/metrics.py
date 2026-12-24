# EXPT_1 rep1 evaluation metrics. Run inside ChimeraX:  chimerax --nogui --offscreen --exit --script "eval_rep1/scripts/metrics.py <config.json>"
# Same method and same model-defined masks for every map; the model (7S8L) is only rigid-placed (receptor), never refined.
#
# Per map (input = its two half maps; full = (h1+h2)/2, no filtering or sharpening):
#   - Q-score per atom (Pintilie et al. 2020: 0-2 A radial shells, sigma 0.6 Gaussian reference, 8 points/shell)
#     for the peptide (7S8L /A K3-K8), the pocket shell (receptor residues within 5 A of the peptide) and the receptor TM core
#   - masked FSC (phase-randomisation corrected, Chen et al. 2013) in soft masks around: peptide; peptide+pocket; receptor+peptide
#   - peptide density level: mean of the 4 A low-passed full map at peptide atoms / at receptor TM-core backbone atoms
import json, sys, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place

cfg = json.load(open(sys.argv[1]))
rng = np.random.default_rng(0)

def load(path):
    v = run(session, f'open {path}')[0]
    return v

def grid_coords(v, xyz_scene):
    """scene xyz -> fractional ijk (data index order x,y,z) of volume v."""
    xyz = v.scene_position.inverse().transform_points(xyz_scene)
    return v.data.xyz_to_ijk(xyz)

def soft_mask(shape_zyx, ijk_atoms, step, r_in=5.0, edge=6.0):
    """1 within r_in A of any atom, cosine edge over `edge` A. Computed with a distance transform on the grid."""
    from scipy import ndimage
    seed = np.zeros(shape_zyx, bool)
    idx = np.round(ijk_atoms).astype(int)
    ok = np.all((idx >= 0) & (idx < np.array(shape_zyx[::-1])), 1)
    idx = idx[ok]
    seed[idx[:, 2], idx[:, 1], idx[:, 0]] = True
    d = ndimage.distance_transform_edt(~seed) * step
    m = np.where(d <= r_in, 1.0, np.where(d >= r_in + edge, 0.0, 0.5 * (1 + np.cos(np.pi * (d - r_in) / edge))))
    return m.astype(np.float32)

def shells(n, step):
    f = np.fft.fftfreq(n, d=step)
    fz, fy, fx = np.meshgrid(f, f, np.fft.rfftfreq(n, d=step), indexing='ij')
    r = np.sqrt(fx**2 + fy**2 + fz**2)
    sh = np.round(r * n * step).astype(int)
    return sh, n // 2

def fsc(a, b, sh, nsh):
    A, B = np.fft.rfftn(a), np.fft.rfftn(b)
    num = np.bincount(sh.ravel(), (A * np.conj(B)).real.ravel(), minlength=nsh + 1)[:nsh]
    da = np.bincount(sh.ravel(), (np.abs(A) ** 2).ravel(), minlength=nsh + 1)[:nsh]
    db = np.bincount(sh.ravel(), (np.abs(B) ** 2).ravel(), minlength=nsh + 1)[:nsh]
    return num / np.sqrt(da * db + 1e-30)

def phase_rand(a, sh, k0):
    A = np.fft.rfftn(a)
    sel = sh >= k0
    ph = np.exp(1j * rng.uniform(0, 2 * np.pi, A.shape))
    A[sel] = np.abs(A[sel]) * ph[sel]
    return np.fft.irfftn(A, s=a.shape)

def res_at(curve, n, step, thr=0.143):
    for k in range(1, len(curve)):
        if curve[k] < thr:
            # linear interpolation of the crossing
            k0, k1 = k - 1, k
            fr = (curve[k0] - thr) / (curve[k0] - curve[k1] + 1e-12)
            kk = k0 + fr
            return n * step / kk if kk > 0 else None
    return 2 * step  # never dropped: Nyquist-limited

def corrected_fsc(h1, h2, m, sh, nsh, n, step):
    unm = fsc(h1, h2, sh, nsh)
    k0 = next((k for k in range(1, nsh) if unm[k] < 0.8), nsh - 1)
    t = fsc(h1 * m, h2 * m, sh, nsh)
    nn = fsc(phase_rand(h1, sh, k0) * m, phase_rand(h2, sh, k0) * m, sh, nsh)
    c = t.copy()
    kc = k0 + 2                      # as RELION: correct from 2 shells past the randomisation start (edge-shell artefact)
    c[kc:] = (t[kc:] - nn[kc:]) / (1 - nn[kc:] + 1e-12)
    return c, t, k0

def lowpass(a, step, res):
    n = a.shape[0]
    sh, _ = shells(n, step)
    F = np.fft.rfftn(a)
    k = n * step / res
    F *= np.exp(-0.5 * (sh / (k / 1.5)) ** 2)     # smooth Gaussian roll-off around res
    return np.fft.irfftn(F, s=a.shape)

def qscores(v_full, atoms, all_xyz, sigma=0.6, npts=8):
    from scipy.spatial import cKDTree
    tree = cKDTree(all_xyz)
    radii = np.arange(0, 2.01, 0.1)
    # reference Gaussian (affine-invariant correlation -> A, B do not matter)
    g = np.exp(-0.5 * (radii / sigma) ** 2)
    fib = np.array([[np.cos(np.pi * (1 + 5 ** .5) * i) * np.sqrt(1 - (1 - 2 * (i + .5) / 64) ** 2),
                     np.sin(np.pi * (1 + 5 ** .5) * i) * np.sqrt(1 - (1 - 2 * (i + .5) / 64) ** 2),
                     1 - 2 * (i + .5) / 64] for i in range(64)])
    out = []
    xyz = atoms.scene_coords
    for p in xyz:
        us, vs = [], []
        for r, gv in zip(radii, g):
            if r == 0:
                pts = p[None, :]
            else:
                cand = p + r * fib
                d_own = r
                dmin, _ = tree.query(cand)
                pts = cand[dmin >= d_own - 1e-3][:npts]   # closer to this atom than to any other
                if len(pts) == 0:
                    continue
            vals = v_full.interpolated_values(pts, point_xform=Place())
            us += list(vals); vs += [gv] * len(vals)
        us, vs = np.array(us), np.array(vs)
        us, vs = us - us.mean(), vs - vs.mean()
        out.append(float((us * vs).sum() / (np.sqrt((us ** 2).sum() * (vs ** 2).sum()) + 1e-30)))
    return np.array(out)

results = {}
run(session, 'close')
model = run(session, f'open {cfg["model"]}')[0]
pep = model.atoms.filter(model.atoms.chain_ids == 'A')
rec = model.atoms.filter(model.atoms.chain_ids == 'R')
run(session, '~select'); run(session, 'select /R & (/A :<5)')
from chimerax.atomic import selected_residues
pocket_res = selected_residues(session); pocket = pocket_res.atoms
tm_core_res = [r for r in rec.unique_residues if r not in set(pocket_res) and r.ss_type == 1]
tm_core = model.residues.__class__(tm_core_res).atoms if tm_core_res else rec
bb = lambda a: a.filter(np.isin(a.names, ['N', 'CA', 'C', 'O']))
run(session, '~select'); run(session, 'select (/R,A) & (/A :<10)')
from chimerax.atomic import selected_atoms
site10 = selected_atoms(session)
all_xyz = model.atoms.scene_coords

for name, spec in cfg['maps'].items():
    v1, v2 = load(spec['h1']), load(spec['h2'])
    if spec.get('flip'):                      # map has the opposite hand to the model: flip both halves (same as the fit)
        f1 = run(session, f'volume flip #{v1.id_string} axis z'); f2 = run(session, f'volume flip #{v2.id_string} axis z')
        run(session, f'close #{v1.id_string},{v2.id_string}')
        v1 = f1[0] if isinstance(f1, list) else f1; v2 = f2[0] if isinstance(f2, list) else f2
    model.position = Place(matrix=np.array(spec['model_pos'])) if spec.get('model_pos') else Place()
    all_xyz = model.atoms.scene_coords
    a1, a2 = v1.full_matrix().astype(np.float64), v2.full_matrix().astype(np.float64)
    step = float(v1.data.step[0]); n = a1.shape[0]
    full = 0.5 * (a1 + a2)
    vf = run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5')
    vf = vf if not isinstance(vf, list) else vf[0]
    sh, nsh = shells(n, step)
    r = {'step': step, 'box': n}
    # masks from model atoms in this map's frame
    masks = {'receptor_pep': rec | pep}     # smaller (peptide / site) masks: masked FSC unreliable (mask-induced correlation dominates), use Q-scores there
    for mk, atoms in masks.items():
        m = soft_mask(a1.shape, grid_coords(v1, atoms.scene_coords), step)
        c, t, k0 = corrected_fsc(a1, a2, m, sh, nsh, n, step)
        r[f'fsc_{mk}'] = {'res_0143': res_at(c, n, step), 'res_05': res_at(c, n, step, 0.5),
                          'curve': [round(float(x), 4) for x in c], 'randomised_from_shell': int(k0)}
    # Q-scores
    q_pep = qscores(vf, pep, all_xyz); q_poc = qscores(vf, pocket, all_xyz); q_core = qscores(vf, bb(tm_core), all_xyz)
    per_res = {}
    for a, q in zip(pep, q_pep):
        per_res.setdefault(f'{a.residue.name}{a.residue.number}', []).append(q)
    r['q'] = {'peptide_mean': float(q_pep.mean()), 'pocket_mean': float(q_poc.mean()), 'tm_core_backbone_mean': float(q_core.mean()),
              'peptide_per_residue': {k: round(float(np.mean(x)), 3) for k, x in per_res.items()},
              'peptide_backbone_mean': float(q_pep[np.isin(pep.names, ['N', 'CA', 'C', 'O'])].mean()),
              'peptide_sidechain_mean': float(q_pep[~np.isin(pep.names, ['N', 'CA', 'C', 'O'])].mean())}
    # density level at 4 A
    lp = lowpass(full, step, 4.0)
    vlp = run(session, f'volume copy #{vf.id_string}'); vlp = vlp if not isinstance(vlp, list) else vlp[0]
    vlp.full_matrix()[:] = lp.astype(np.float32); vlp.data.values_changed() if hasattr(vlp.data, 'values_changed') else None
    vlp.matrix_changed()
    dpep = vlp.interpolated_values(pep.scene_coords, point_xform=Place())
    dcore = vlp.interpolated_values(bb(tm_core).scene_coords, point_xform=Place())
    dpoc = vlp.interpolated_values(pocket.scene_coords, point_xform=Place())
    r['density_rel_tm_core'] = {'peptide': float(dpep.mean() / dcore.mean()), 'pocket': float(dpoc.mean() / dcore.mean())}
    results[name] = r
    print('MET', name, json.dumps({k: (v['res_0143'] if isinstance(v, dict) and 'res_0143' in v else None) for k, v in r.items() if k.startswith('fsc')}),
          json.dumps({k: round(v, 3) for k, v in r['q'].items() if isinstance(v, float)}), json.dumps({k: round(v, 3) for k, v in r['density_rel_tm_core'].items()}), flush=True)
    run(session, f'close #{v1.id_string},{v2.id_string},{vf.id_string},{vlp.id_string}')

json.dump(results, open(cfg['out'], 'w'), indent=1)
print('WROTE', cfg['out'])
