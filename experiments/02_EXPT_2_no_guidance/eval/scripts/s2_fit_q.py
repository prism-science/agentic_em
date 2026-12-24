"""EXPT_2 Section 2 (model-based metrics), part 1 — rigid fit + Q-scores.

Port of EXPT_1 scripts/s2_fit_q.py. Method identical: same deposited model (7S8L, all chains), same
steps for every map -- full = (half A + half B)/2 on the NATIVE grid with no filtering or sharpening;
rigid-body `fitmap` (resolution 3 A, correlation) of the scored chains starting from out/poses.json;
Pintilie 2020 Q-scores (0-2 A shells step 0.1, sigma 0.6, 8 points per shell, correlation about the
mean) over every heavy atom of the scored chains; per-residue peptide Q; Q of receptor-contacting
peptide side chains; and the fraction of peptide heavy atoms inside the contour at EQUAL ENCLOSED
VOLUME on the figure maps.

EXPT_2 differences:
  * NO map is z-flipped (EXPT_1 flipped arm1's mirrored maps; the PI confirmed all three EXPT_2 arms
    correctly handed, and model-to-map CC is 0.87-0.91).
  * model and figure maps come from the EXPT_2 tree / EXPT_1's read-only reference copies.
  * the local set is arm1 J483, arm2 J545, arm3 J593 (only arm2 delivered one; the other two were
    pulled read-only from PRISM, PI-approved).

Run from EXPT_2/:
    chimerax --nogui --offscreen --exit --script "eval_rep1/scripts/s2_fit_q.py"
"""
import json, os, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
from scipy.spatial import cKDTree
import os as _os
# EXPT_2 PRODUCED-TIER switch (PI 2026-12-05). EVAL_TIER=produced scores the three maps an arm
# MADE but did not deliver, reading/writing sp_*.json. Unset (the default) is byte-for-byte the
# primary behaviour: same inputs, same outputs, same numbers.
PFX = 'sp_' if _os.environ.get('EVAL_TIER') == 'produced' else ''
exec(open('eval_rep1/scripts/maplist.py').read())   # E, M, MAPS, MODEL, REF_H
REF7S8L = '../EXPT_1/harness/eval_rep1/ref/7S8L.cif'   # read-only reuse, as EXPT_1 used it
CHAINS = {'consensus': ['R', 'A', 'B', 'C', 'D', 'E'], 'local': ['R', 'A']}
CNAME = {'R': 'receptor', 'A': 'peptide', 'B': 'Galpha', 'C': 'Gbeta', 'D': 'Ggamma', 'E': 'scFv16'}
BB = ['N', 'CA', 'C', 'O']

# Fibonacci sphere directions; Pintilie: up to 8 points per shell that are closer to this atom than to any other
NF = 64
_i = np.arange(NF) + 0.5
FIB = np.stack([np.cos(np.pi * (1 + 5 ** .5) * _i) * np.sqrt(1 - (1 - 2 * _i / NF) ** 2),
                np.sin(np.pi * (1 + 5 ** .5) * _i) * np.sqrt(1 - (1 - 2 * _i / NF) ** 2), 1 - 2 * _i / NF], 1)
RAD = np.round(np.arange(0, 2.01, 0.1), 2); SIG = 0.6; NP = 8

def qscores(vol, xyz, all_xyz):
    tree = cKDTree(all_xyz)
    pts, owner, ref = [], [], []
    for r in RAD:
        g = np.exp(-0.5 * (r / SIG) ** 2)
        if r == 0:
            pts.append(xyz); owner.append(np.arange(len(xyz))); ref.append(np.full(len(xyz), g)); continue
        cand = (xyz[:, None, :] + r * FIB[None]).reshape(-1, 3)
        d, _ = tree.query(cand)
        ok = (d >= r - 1e-3).reshape(len(xyz), NF)
        keep = ok & (np.cumsum(ok, 1) <= NP)
        ia, ib = np.nonzero(keep)
        pts.append(cand.reshape(len(xyz), NF, 3)[ia, ib]); owner.append(ia); ref.append(np.full(len(ia), g))
    pts, owner, ref = np.concatenate(pts), np.concatenate(owner), np.concatenate(ref)
    u = vol.interpolated_values(pts, point_xform=Place()).astype(np.float64)
    n = np.bincount(owner, minlength=len(xyz)).astype(float)
    mu, mv = np.bincount(owner, u) / n, np.bincount(owner, ref) / n
    du, dv = u - mu[owner], ref - mv[owner]
    return np.bincount(owner, du * dv) / np.sqrt(np.bincount(owner, du * du) * np.bincount(owner, dv * dv) + 1e-30)

def one(x):
    return x[0] if isinstance(x, (list, tuple)) else x

res = {}
for key, sset, arm, job, h1, h2, flip, pose, figmap in MAPS:
    run(session, 'close')
    # EXPT_1 uses ref/7S8L.cif for the fit + Q-scores and viz/model/7S8L_full.cif for the contour step.
    # They hold the SAME 8,177 atoms and chains (verified; they differ only as a ChimeraX re-save), but
    # keep the same two files so this is a faithful port rather than a near-copy.
    mdl = one(run(session, f'open {REF7S8L}'))
    v1, v2 = one(run(session, f'open {h1}')), one(run(session, f'open {h2}'))
    if flip:
        f1, f2 = one(run(session, f'volume flip #{v1.id_string} axis z')), one(run(session, f'volume flip #{v2.id_string} axis z'))
        run(session, f'close #{v1.id_string},{v2.id_string}'); v1, v2 = f1, f2
    vf = one(run(session, f'volume add #{v1.id_string} #{v2.id_string} scaleFactors 0.5,0.5'))
    vf.position = Place()
    mdl.position = Place(matrix=np.array(pose)) if pose else Place()
    ch = CHAINS[sset]; cs = ','.join(ch)
    heavy = mdl.atoms.filter(mdl.atoms.element_names != 'H')
    scored = heavy.filter(np.isin(heavy.chain_ids, ch))
    x0 = scored.scene_coords.copy()
    fr = run(session, f'fitmap #{mdl.id_string}/{cs} & ~H inMap #{vf.id_string} resolution 3 moveWholeMolecules true')
    x1 = scored.scene_coords
    fit = {'start_to_fit_rmsd_A': float(np.sqrt(((x1 - x0) ** 2).sum(1).mean())),
           'fitmap_corr_res3': float(fr[0].correlation()) if fr and hasattr(fr[0], 'correlation') else None,
           'model_pos': mdl.position.matrix.tolist()}
    # files for cctbx (map frame = model frame after this)
    wd = f'{E}/work/s2/{key}'; os.makedirs(wd, exist_ok=True)
    run(session, f'save {wd}/full.mrc models #{vf.id_string}')
    run(session, f'save {wd}/model.cif models #{mdl.id_string} relModel #{vf.id_string}')
    run(session, f'save {wd}/model_scored.pdb models #{mdl.id_string} relModel #{vf.id_string}')
    # Q-scores
    q = qscores(vf, scored.scene_coords, heavy.scene_coords)
    cids, names = scored.chain_ids, scored.names
    resn = np.array([f'{a.residue.name}{a.residue.number}' for a in scored])
    r = {'set': sset, 'arm': arm, 'job': job, 'step_A': float(vf.data.step[0]), 'box': int(vf.data.size[0]), 'fit': fit,
         'q_chain': {CNAME[c]: float(q[cids == c].mean()) for c in ch},
         'q_chain_backbone': {CNAME[c]: float(q[(cids == c) & np.isin(names, BB)].mean()) for c in ch}}
    pep = cids == 'A'
    order = []
    for n_ in resn[pep]:
        if n_ not in order: order.append(n_)
    r['pep_profile'] = {n_: {'all': float(q[pep & (resn == n_)].mean()),
                             'bb': float(q[pep & (resn == n_) & np.isin(names, BB)].mean()),
                             'sc': (float(q[pep & (resn == n_) & ~np.isin(names, BB)].mean()) if (pep & (resn == n_) & ~np.isin(names, BB)).any() else None)}
                        for n_ in order}
    r['pep_q_mean'] = float(q[pep].mean())
    # receptor-contacting peptide side-chain atoms (<= 4 A of any receptor heavy atom)
    rec_tree = cKDTree(scored.scene_coords[cids == 'R'])
    sc_pep = pep & ~np.isin(names, BB)
    dmin, _ = rec_tree.query(scored.scene_coords[sc_pep])
    cont = np.zeros(len(q), bool); cont[np.nonzero(sc_pep)[0][dmin <= 4.0]] = True
    r['pep_contact_sc'] = {'n_atoms': int(cont.sum()), 'q_mean': float(q[cont].mean()),
                           'residues': sorted(set(resn[cont]), key=lambda s: int(s[3:]))}
    r['q_atoms_peptide'] = [[str(resn[i]), str(names[i]), round(float(q[i]), 4)] for i in np.nonzero(pep)[0]]
    # fraction of peptide atoms inside contour at equal enclosed volume (figure map, common grid, 7S8L frame)
    run(session, 'close')
    mdl0 = one(run(session, f'open {MODEL}'))
    fm = one(run(session, f'open {E}/viz/maps/{figmap}.mrc'))
    a = fm.full_matrix(); vox = float(np.prod(fm.data.step))
    hv = mdl0.atoms.filter(mdl0.atoms.element_names != 'H'); sc_ = hv.filter(np.isin(hv.chain_ids, ch))
    V = 1.21 * float(sc_.elements.masses.sum())
    nvox = int(round(V / vox)); thr = float(np.sort(a.ravel())[::-1][nvox])
    pv = fm.interpolated_values(sc_.filter(sc_.chain_ids == 'A').scene_coords, point_xform=Place())
    r['pep_inside_equal_volume'] = {'frac': float((pv >= thr).mean()), 'level': thr, 'volume_A3': V}
    res[key] = r
    print('S2', key, json.dumps({'fit': round(fit['start_to_fit_rmsd_A'], 2), 'q': {k: round(v, 3) for k, v in r['q_chain'].items()},
                                 'pep': round(r['pep_q_mean'], 3), 'contact_sc': round(r['pep_contact_sc']['q_mean'], 3),
                                 'inside': round(r['pep_inside_equal_volume']['frac'], 3)}), flush=True)
json.dump(res, open(f'{E}/out/{PFX}s2_fit_q.json', 'w'), indent=1)
print('WROTE', f'{E}/out/{PFX}s2_fit_q.json')
