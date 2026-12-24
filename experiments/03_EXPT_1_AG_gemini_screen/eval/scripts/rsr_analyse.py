# EXPT_1_AG Phenix real-space refinement analysis -> out/rsr.json
import json
import os
import re
import numpy as np

E = '<AGENTIC_EM_ROOT>/EXPT_1_AG/eval_rep1'
W = f'{E}/work/rsr'
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
ONE = {'ALA': 'A', 'ARG': 'R', 'ASN': 'N', 'ASP': 'D', 'CYS': 'C', 'GLN': 'Q', 'GLU': 'E', 'GLY': 'G', 'HIS': 'H',
       'ILE': 'I', 'LEU': 'L', 'LYS': 'K', 'MET': 'M', 'PHE': 'F', 'PRO': 'P', 'SER': 'S', 'THR': 'T', 'TRP': 'W',
       'TYR': 'Y', 'VAL': 'V'}


def short(r):
    m = re.match(r'([A-Z]{3})(-?\d+)', r)
    return ONE.get(m.group(1), m.group(1)) + m.group(2) if m else r


def read_pdb(p):
    A = {}
    for l in open(p):
        if l.startswith(('ATOM', 'HETATM')):
            el = l[76:78].strip() or l[12:16].strip()[0]
            if el == 'H':
                continue
            A[(l[21], int(l[22:26]), l[17:20].strip(), l[12:16].strip())] = np.array([
                float(l[30:38]), float(l[38:46]), float(l[46:54])
            ])
    return A


def kabsch(P, Q):
    pc, qc = P.mean(0), Q.mean(0)
    U, S, Vt = np.linalg.svd((P - pc).T @ (Q - qc))
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1, 1, d]) @ U.T
    return R, qc - R @ pc


def tmca(A):
    return {k: v for k, v in A.items() if k[0] == 'R' and k[3] == 'CA' and any(a <= k[1] <= b for a, b in TM)}


def compare(A, B):
    ka, kb = tmca(A), tmca(B)
    ks = sorted(set(ka) & set(kb))
    R, t = kabsch(np.array([kb[k] for k in ks]), np.array([ka[k] for k in ks]))
    fit = float(np.sqrt(np.mean([np.sum((R @ kb[k] + t - ka[k]) ** 2) for k in ks])))
    pk = sorted(k for k in set(A) & set(B) if k[0] == 'A')
    d2 = {k: float(np.sum((R @ B[k] + t - A[k]) ** 2)) for k in pk}
    res = {}
    for k, v in d2.items():
        res.setdefault(f'{k[2]}{k[1]}', []).append(v)
    return {
        'pep_rmsd': float(np.sqrt(np.mean(list(d2.values())))),
        'per_res': {r: float(np.sqrt(np.mean(v))) for r, v in res.items()},
        'n_pep_atoms': len(pk),
        'n_tm_ca': len(ks),
        'tm_ca_fit_rmsd': fit,
    }


def contacts(A, resname_num, cut=4.0):
    pa = [v for k, v in A.items() if k[0] == 'A' and f'{k[2]}{k[1]}' == resname_num]
    out = set()
    for k, v in A.items():
        if k[0] == 'R' and min(np.linalg.norm(v - p) for p in pa) <= cut:
            out.add(f'{k[2]}{k[1]}')
    return out


def fsc_curve(p):
    x, y = [], []
    for l in open(p):
        s = l.split()
        if len(s) == 2:
            try:
                x.append(float(s[0]))
                y.append(float(s[1]))
            except ValueError:
                pass
    return np.array(x), np.array(y)


def per_map(key):
    d = f'{W}/{key}'
    o = {'key': key, 'd_fsc': float(open(f'{d}/d_fsc.txt').read())}
    if os.path.exists(f'{d}/map_corr.log'):
        t = open(f'{d}/map_corr.log').read()
        for k in ('CC_mask', 'CC_volume', 'CC_peaks', 'CC_box'):
            m = re.search(rf'{k}\s*:\s*([-0-9.]+)', t)
            o[k] = float(m.group(1)) if m else None
        pc = re.search(r'Per chain:.*?\n(.*?)\nMain chain', t, re.S)
        if pc:
            for l in pc.group(1).splitlines():
                s = l.split()
                if len(s) >= 5 and s[0] in ('A', 'R'):
                    o[f'CC_chain_{s[0]}'] = float(s[1])
    if os.path.exists(f'{d}/molprobity.out'):
        t = open(f'{d}/molprobity.out').read()
        for k, lab in (
            ('rama_outliers_pct', 'Ramachandran outliers'),
            ('rama_favored_pct', 'favored'),
            ('rotamer_outliers_pct', 'Rotamer outliers'),
            ('clashscore', 'Clashscore'),
            ('rms_bonds', r'RMS\(bonds\)'),
            ('rms_angles', r'RMS\(angles\)'),
            ('molprobity_score', 'MolProbity score'),
        ):
            m = re.search(rf'{lab}\s*=\s*([-0-9.]+)', t.split('Summary')[-1])
            o[k] = float(m.group(1)) if m else None
    w, f = f'{d}/ovf_work/map_model_fsc.log', f'{d}/ovf_free/map_model_fsc.log'
    if os.path.exists(w) and os.path.exists(f):
        xw, yw = fsc_curve(w)
        xf, yf = fsc_curve(f)
        n = min(len(xw), len(xf))
        sel = xw[:n] <= 1 / o['d_fsc']
        o['overfit'] = {
            'mean_fsc_work': float(yw[:n][sel].mean()),
            'mean_fsc_free': float(yf[:n][sel].mean()),
            'mean_work_minus_free': float((yw[:n] - yf[:n])[sel].mean()),
            'max_work_minus_free': float((yw[:n] - yf[:n])[sel].max()),
            'curve': {'inv_res': xw[:n].tolist(), 'work': yw[:n].tolist(), 'free': yf[:n].tolist()},
        }
    return o


keys = sorted(k for k in os.listdir(W) if os.path.exists(f'{W}/{k}/rsr_full.pdb'))
M = {k: per_map(k) for k in keys}
MOD = {k: {m: read_pdb(f'{W}/{k}/rsr_{m}.pdb') for m in ('full', 'h1', 'h2') if os.path.exists(f'{W}/{k}/rsr_{m}.pdb')} for k in keys}
for k in keys:
    if 'h1' in MOD[k] and 'h2' in MOD[k]:
        M[k]['coord_error'] = compare(MOD[k]['h1'], MOD[k]['h2'])


def pair(a, b):
    c = compare(MOD[a]['full'], MOD[b]['full'])
    ea, eb = M[a]['coord_error'], M[b]['coord_error']
    err = max(ea['pep_rmsd'], eb['pep_rmsd'])
    rows = []
    for r, dv in c['per_res'].items():
        er = max(ea['per_res'].get(r, np.nan), eb['per_res'].get(r, np.nan))
        rows.append({
            'res': short(r), 'diff_A': dv, 'error_A': er, 'ratio': dv / er if er > 0 else None,
            'contacts_R': sorted({short(x) for x in contacts(MOD[a]['full'], r) | contacts(MOD[b]['full'], r)},
                                 key=lambda s: int(re.sub(r'[^0-9-]', '', s))),
        })
    return {'a': a, 'b': b, 'diff_A': c['pep_rmsd'], 'error_A': err, 'ratio': c['pep_rmsd'] / err,
            'tm_ca_fit_rmsd': c['tm_ca_fit_rmsd'], 'n_pep_atoms': c['n_pep_atoms'], 'per_res': rows}


full = json.load(open(f'{E}/out/fullmaps.json'))
out = {'maps': M, 'section2_vs_published': {}}
if 'ref_consensus' in MOD:
    for k in sorted(full):
        if k in MOD:
            out['section2_vs_published'][k] = pair('ref_consensus', k)

json.dump(out, open(f'{E}/out/rsr.json', 'w'), indent=1)
f2 = lambda x: '-' if x is None else f'{x:.2f}'
print('MAP                 d_fsc CCmask CC_pep  err_pep  MPscore clash rama_out rot_out  FSCwork FSCfree  w-f')
for k in keys:
    o = M[k]
    ov = o.get('overfit', {})
    print(f"{k:19s} {o['d_fsc']:5.2f} {f2(o.get('CC_mask')):>6} {f2(o.get('CC_chain_A')):>6}  "
          f"{f2(o.get('coord_error', {}).get('pep_rmsd')):>6}  "
          f"{f2(o.get('molprobity_score')):>6} {f2(o.get('clashscore')):>5} "
          f"{f2(o.get('rama_outliers_pct')):>7} {f2(o.get('rotamer_outliers_pct')):>7}  "
          f"{f2(ov.get('mean_fsc_work')):>6} {f2(ov.get('mean_fsc_free')):>6} {f2(ov.get('mean_work_minus_free')):>5}")
print('\nSECTION 2 vs published')
for lab, p in out['section2_vs_published'].items():
    print(f"  {lab}: diff {p['diff_A']:.2f} A, error {p['error_A']:.2f} A, ratio {p['ratio']:.2f}")
