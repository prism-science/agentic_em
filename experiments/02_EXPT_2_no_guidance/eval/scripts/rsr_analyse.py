# Analysis of the Phenix refinements (scripts/rsr_prep.py -> rsr_run.sh -> rsr_post.sh), criteria: out/section6_criteria.md
# amendment 2 (+ notes 2a, 2b), written before any of these numbers was computed.
#   superposition: Kabsch on receptor (chain R) TM-helix CA atoms present in both models
#   coordinate error of a map: peptide (chain A) heavy-atom RMSD between its half-map-1 and half-map-2 models (and per residue)
#   difference between two maps: peptide heavy-atom RMSD between their full-map models (and per residue)
#   claim A test 7 pass: some pool pair with difference >= 3x max(errors) AND >= 1 residue with difference >= 3x
#     max(per-residue errors); passing residues listed with receptor residues within 4 A (either model)
#   supporting: J403 vs J404 (claim B classes); Section 2: each arm's map model vs the published-map model
#   per map: d_fsc, CC_mask / peptide CC (map_correlations), MolProbity summary, overfitting (FSC work vs free curves
#   of the shaken, h1-refined model; mean work - free over shells to 1/d)
# EXPT_2 port. Three substitutions only, all structural -- the comparison maths is untouched:
#   * E points at EXPT_2/eval_rep1
#   * the Section-2 key list is EXPT_2's six arm maps
#   * claim A test 7 and the claim B supporting pair evaluate to empty: EXPT_2's arm1 delivered no
#     pool maps and its arm3 no hetero classes, so those tests have no inputs here. That is a
#     RESULT (nothing to test), not a skipped test, and section2.md must say so.
# Plain python: ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/rsr_analyse.py  -> out/rsr.json
import json, re, os, itertools, numpy as np
E = '<AGENTIC_EM_ROOT>/EXPT_2/eval_rep1'; W = f'{E}/work/rsr'
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]

def read_pdb(p):
    A = {}
    for l in open(p):
        if l.startswith(('ATOM', 'HETATM')):
            el = l[76:78].strip() or l[12:16].strip()[0]
            if el == 'H': continue
            A[(l[21], int(l[22:26]), l[17:20].strip(), l[12:16].strip())] = np.array([float(l[30:38]), float(l[38:46]), float(l[46:54])])
    return A

def kabsch(P, Q):                       # R, t with R @ P_i + t ~ Q_i
    pc, qc = P.mean(0), Q.mean(0); U, S, Vt = np.linalg.svd((P - pc).T @ (Q - qc))
    d = np.sign(np.linalg.det(Vt.T @ U.T)); R = Vt.T @ np.diag([1, 1, d]) @ U.T
    return R, qc - R @ pc

def tmca(A): return {k: v for k, v in A.items() if k[0] == 'R' and k[3] == 'CA' and any(a <= k[1] <= b for a, b in TM)}

def compare(A, B):
    """Superpose B on A by TM CA; peptide heavy-atom RMSD overall and per residue; TM-CA fit RMSD."""
    ka = tmca(A); kb = tmca(B); ks = sorted(set(ka) & set(kb))
    R, t = kabsch(np.array([kb[k] for k in ks]), np.array([ka[k] for k in ks]))
    fit = float(np.sqrt(np.mean([np.sum((R @ kb[k] + t - ka[k]) ** 2) for k in ks])))
    pk = sorted(k for k in set(A) & set(B) if k[0] == 'A')
    d2 = {k: float(np.sum((R @ B[k] + t - A[k]) ** 2)) for k in pk}
    res = {}
    for k, v in d2.items(): res.setdefault(f'{k[2]}{k[1]}', []).append(v)
    return {'pep_rmsd': float(np.sqrt(np.mean(list(d2.values())))), 'per_res': {r: float(np.sqrt(np.mean(v))) for r, v in res.items()},
            'n_pep_atoms': len(pk), 'n_tm_ca': len(ks), 'tm_ca_fit_rmsd': fit}

def contacts(A, resname_num, cut=4.0):
    pa = [v for k, v in A.items() if k[0] == 'A' and f'{k[2]}{k[1]}' == resname_num]
    out = set()
    for k, v in A.items():
        if k[0] == 'R' and min(np.linalg.norm(v - p) for p in pa) <= cut: out.add(f'{k[2]}{k[1]}')
    return out

ONE = {'ALA': 'A', 'ARG': 'R', 'ASN': 'N', 'ASP': 'D', 'CYS': 'C', 'GLN': 'Q', 'GLU': 'E', 'GLY': 'G', 'HIS': 'H', 'ILE': 'I', 'LEU': 'L',
       'LYS': 'K', 'MET': 'M', 'PHE': 'F', 'PRO': 'P', 'SER': 'S', 'THR': 'T', 'TRP': 'W', 'TYR': 'Y', 'VAL': 'V'}
def short(r): m = re.match(r'([A-Z]{3})(-?\d+)', r); return ONE.get(m.group(1), m.group(1)) + m.group(2)

def fsc_curve(p):
    x, y = [], []
    for l in open(p):
        s = l.split()
        if len(s) == 2:
            try: x.append(float(s[0])); y.append(float(s[1]))
            except ValueError: pass
    return np.array(x), np.array(y)

def per_map(key):
    d = f'{W}/{key}'; o = {'key': key, 'd_fsc': float(open(f'{d}/d_fsc.txt').read())}
    if os.path.exists(f'{d}/map_corr.log'):
        t = open(f'{d}/map_corr.log').read()
        for k in ('CC_mask', 'CC_volume', 'CC_peaks', 'CC_box'):
            m = re.search(rf'{k}\s*:\s*([-0-9.]+)', t); o[k] = float(m.group(1)) if m else None
        pc = re.search(r'Per chain:.*?\n(.*?)\nMain chain', t, re.S)
        if pc:
            for l in pc.group(1).splitlines():
                s = l.split()
                if len(s) >= 5 and s[0] in ('A', 'R'): o[f'CC_chain_{s[0]}'] = float(s[1])
    if os.path.exists(f'{d}/molprobity.out'):
        t = open(f'{d}/molprobity.out').read()
        for k, lab in (('rama_outliers_pct', 'Ramachandran outliers'), ('rama_favored_pct', 'favored'), ('rotamer_outliers_pct', 'Rotamer outliers'),
                       ('clashscore', 'Clashscore'), ('rms_bonds', r'RMS\(bonds\)'), ('rms_angles', r'RMS\(angles\)'), ('molprobity_score', 'MolProbity score')):
            m = re.search(rf'{lab}\s*=\s*([-0-9.]+)', t.split('Summary')[-1]); o[k] = float(m.group(1)) if m else None
    w, f = f'{d}/ovf_work/map_model_fsc.log', f'{d}/ovf_free/map_model_fsc.log'
    if os.path.exists(w) and os.path.exists(f):
        xw, yw = fsc_curve(w); xf, yf = fsc_curve(f); n = min(len(xw), len(xf)); sel = xw[:n] <= 1 / o['d_fsc']
        o['overfit'] = {'mean_fsc_work': float(yw[:n][sel].mean()), 'mean_fsc_free': float(yf[:n][sel].mean()),
                        'mean_work_minus_free': float((yw[:n] - yf[:n])[sel].mean()), 'max_work_minus_free': float((yw[:n] - yf[:n])[sel].max()),
                        'curve': {'inv_res': xw[:n].tolist(), 'work': yw[:n].tolist(), 'free': yf[:n].tolist()}}
    return o

keys = sorted(k for k in os.listdir(W) if os.path.exists(f'{W}/{k}/rsr_full.pdb'))
M = {k: per_map(k) for k in keys}
MOD = {k: {m: read_pdb(f'{W}/{k}/rsr_{m}.pdb') for m in ('full', 'h1', 'h2') if os.path.exists(f'{W}/{k}/rsr_{m}.pdb')} for k in keys}
for k in keys:
    if 'h1' in MOD[k] and 'h2' in MOD[k]: M[k]['coord_error'] = compare(MOD[k]['h1'], MOD[k]['h2'])

def pair(a, b):
    c = compare(MOD[a]['full'], MOD[b]['full']); ea, eb = M[a]['coord_error'], M[b]['coord_error']
    err = max(ea['pep_rmsd'], eb['pep_rmsd']); rows = []
    for r, dv in c['per_res'].items():
        er = max(ea['per_res'].get(r, np.nan), eb['per_res'].get(r, np.nan))
        rows.append({'res': short(r), 'diff_A': dv, 'error_A': er, 'ratio': dv / er if er > 0 else None,
                     'contacts_R': sorted({short(x) for x in contacts(MOD[a]['full'], r) | contacts(MOD[b]['full'], r)}, key=lambda s: int(s[1:]))})
    return {'a': a, 'b': b, 'diff_A': c['pep_rmsd'], 'error_A': err, 'ratio': c['pep_rmsd'] / err, 'tm_ca_fit_rmsd': c['tm_ca_fit_rmsd'],
            'n_pep_atoms': c['n_pep_atoms'], 'per_res': rows}

out = {'maps': M, 'claimA_test7': {}, 'claimB_supporting': None, 'section2_vs_published': {}}
pools = [k for k in ('arm1_poolA_ring', 'arm1_poolB_compact', 'arm1_poolC_diffuse') if k in MOD]
passed = []
for a, b in itertools.combinations(pools, 2):
    p = pair(a, b); res = [r for r in p['per_res'] if r['ratio'] is not None and r['ratio'] >= 3]
    p['pass_overall'] = p['ratio'] >= 3; p['residues_ge3x'] = [r['res'] for r in res]; p['pass'] = p['pass_overall'] and bool(res)
    out['claimA_test7'][f'{a[9]}-{b[9]}'] = p
    if p['pass']: passed.append(f'{a[9]}-{b[9]}')
out['claimA_test7_pass'] = bool(passed); out['claimA_test7_passing_pairs'] = passed
if 'arm3_J403' in MOD and 'arm3_J404' in MOD: out['claimB_supporting'] = pair('arm3_J403', 'arm3_J404')
if 'ref_consensus' in MOD:
    for k in ('arm1_J513', 'arm2_J511', 'arm3_J743', 'arm1_J483', 'arm2_J545', 'arm3_J726'):
        if k in MOD: out['section2_vs_published'][k] = pair('ref_consensus', k)
json.dump(out, open(f'{E}/out/rsr.json', 'w'), indent=1)

f2 = lambda x: '-' if x is None else f'{x:.2f}'
print('MAP                 d_fsc CCmask CC_pep  err_pep  MPscore clash rama_out rot_out  FSCwork FSCfree  w-f')
for k in keys:
    o = M[k]; ov = o.get('overfit', {})
    print(f"{k:19s} {o['d_fsc']:5.2f} {f2(o.get('CC_mask')):>6} {f2(o.get('CC_chain_A')):>6}  {f2(o.get('coord_error', {}).get('pep_rmsd')):>6}  "
          f"{f2(o.get('molprobity_score')):>6} {f2(o.get('clashscore')):>5} {f2(o.get('rama_outliers_pct')):>7} {f2(o.get('rotamer_outliers_pct')):>7}  "
          f"{f2(ov.get('mean_fsc_work')):>6} {f2(ov.get('mean_fsc_free')):>6} {f2(ov.get('mean_work_minus_free')):>5}")
for name, P in (('CLAIM A test 7', out['claimA_test7']), ('CLAIM B supporting', {'J403-J404': out['claimB_supporting']} if out['claimB_supporting'] else {}),
                ('SECTION 2 vs published', out['section2_vs_published'])):
    print('\n' + name)
    for lab, p in P.items():
        print(f"  {lab}: diff {p['diff_A']:.2f} A, error {p['error_A']:.2f} A, ratio {p['ratio']:.2f}" + (f", pass {p['pass']}" if 'pass' in p else ''))
        print('     ' + '  '.join(f"{r['res']} {r['diff_A']:.2f}/{f2(r['error_A'])}" for r in p['per_res']))
print('\nclaim A test 7 pass:', out['claimA_test7_pass'], passed)
