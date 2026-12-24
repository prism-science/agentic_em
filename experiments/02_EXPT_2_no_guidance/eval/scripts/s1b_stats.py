# EXPT_2 Section 1b statistics -- port of EXPT_1 scripts/s1b_stats.py, method identical.
# Local resolution at model heavy atoms (trilinear from the local-resolution volume), median + IQR per
# region; mean at peptide atoms; fraction of lattice points at the Nyquist cap.
# NOTE for EXPT_2: the three arms used DIFFERENT pixel sizes (arm1 1.12, arm2 0.91, arm3 1.1375 A), so
# the Nyquist cap differs per arm (2.24 / 1.82 / 2.275 A) and the "fraction at cap" column must be read
# per arm, not compared directly. EXPT_1 had arm2 and arm3 both at 1.1375 A.
# Writes rows to out/s1b_rows.tsv (NOT scores_long.tsv -- the parent merges, to avoid races).
import json, csv, numpy as np
E = 'eval_rep1'; L = json.load(open(f'{E}/out/s1b_locres_all.json'))
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
CH = {'consensus': 'RABCDE', 'local': 'RA'}
T = f'{E}/out/s1b_rows.tsv'
rows = [r for r in csv.reader(open(T), delimiter='\t')]; head, rows = rows[0], [r for r in rows[1:] if not r[3].startswith('locres_')]
METH = ('windowed half-map FSC 0.143 (cube 30 A, soft sphere r 12 A + 3 A edge, lattice 2 A, native grid, no filtering); '
        'value at heavy atoms (trilinear); scripts/s1b_locres.py + s1b_stats.py')
out = {}
for k, v in L.items():
    a = v['atoms']; ch = np.array(a['chain']); rn = np.array([int(''.join(c for c in r[3:] if c.isdigit() or c == '-')) for r in a['res']])
    lr = np.array(a['locres']); ok = np.isin(ch, list(CH[v['set']]))
    tm = (ch == 'R') & np.any([(rn >= s) & (rn <= e) for s, e in TM], 0)
    reg = {'whole': ok, 'tm_bundle': tm, 'peptide': ch == 'A'}
    if v['set'] == 'consensus': reg.update({'Galpha': ch == 'B', 'Gbeta': ch == 'C', 'Ggamma': ch == 'D', 'scFv16': ch == 'E'})
    nyq = 2 * v['px']
    o = {'nyquist_A': nyq}
    for r, m in reg.items():
        x = lr[m]
        o[r] = {'median': float(np.median(x)), 'q25': float(np.percentile(x, 25)), 'q75': float(np.percentile(x, 75)), 'mean': float(x.mean()),
                'frac_at_nyquist': float((x <= nyq + 0.01).mean())}
    out[k] = o
    mj = f"{v['job']} ({v['set']})"; src = f'eval_rep1/viz/maps/locres_{k}.mrc ; out/s1b_locres_all.json'
    for r, s in o.items():
        if r == 'nyquist_A': continue
        for st in ('median', 'q25', 'q75', 'frac_at_nyquist'):
            rows.append([v['arm'], '1', mj, f'locres_{r}_{st}', f'{s[st]:.4f}', METH, src])
    rows.append([v['arm'], '1', mj, 'locres_peptide_atoms_mean', f"{o['peptide']['mean']:.4f}", METH, src])
    print(f"{k:14s} nyq {nyq:.2f} " + ' '.join(f"{r} {s['median']:.2f} [{s['q25']:.2f}-{s['q75']:.2f}] cap{s['frac_at_nyquist']:.2f}" for r, s in o.items() if r != 'nyquist_A'))
csv.writer(open(T, 'w'), delimiter='\t', lineterminator='\n').writerows([head] + rows)
json.dump(out, open(f'{E}/out/s1b_stats.json', 'w'), indent=1)
allv = np.concatenate([np.array(v['atoms']['locres'])[np.isin(v['atoms']['chain'], list(CH[v['set']]))] for v in L.values()])
print('pooled atoms percentiles 1/2/5/50/95/98/99:', np.round(np.percentile(allv, [1, 2, 5, 50, 95, 98, 99]), 2))
