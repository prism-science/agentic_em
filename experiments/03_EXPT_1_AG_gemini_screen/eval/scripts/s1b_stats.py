# EXPT_1_AG Section 1b statistics — merges per-key s1b_locres_*.json into s1b_locres_all.json if needed,
# computes region medians/IQRs/Nyquist-cap fractions, writes out/s1b_stats.json & out/s1b_rows.tsv.
import csv
import glob
import json
import os
import numpy as np

E = 'eval_rep1'
all_p = f'{E}/out/s1b_locres_all.json'
if os.path.exists(all_p):
    L = json.load(open(all_p))
else:
    L = {}
    for p in sorted(glob.glob(f'{E}/out/s1b_locres_*.json')):
        if p.endswith('_all.json'):
            continue
        L.update(json.load(open(p)))
    json.dump(L, open(all_p, 'w'))
    print(f'merged {len(L)} maps -> {all_p}')

TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
CH = {'consensus': 'RABCDE', 'local': 'RA'}
HEAD = ['arm', 'replicate', 'map_job', 'metric', 'value', 'method', 'source_file']
METH = ('windowed half-map FSC 0.143 (cube 30 A, soft sphere r 12 A + 3 A edge, lattice 2 A, native grid, no filtering); '
        'value at heavy atoms (trilinear); scripts/s1b_locres.py + s1b_stats.py')
rows, out = [], {}
for k, v in L.items():
    a = v['atoms']
    ch = np.array(a['chain'])
    rn = np.array([int(''.join(c for c in r[3:] if c.isdigit() or c == '-')) for r in a['res']])
    lr = np.array(a['locres'])
    ok = np.isin(ch, list(CH[v['set']]))
    tm = (ch == 'R') & np.any([(rn >= s) & (rn <= e) for s, e in TM], 0)
    reg = {'whole': ok, 'tm_bundle': tm, 'peptide': ch == 'A'}
    if v['set'] == 'consensus':
        reg.update({'Galpha': ch == 'B', 'Gbeta': ch == 'C', 'Ggamma': ch == 'D', 'scFv16': ch == 'E'})
    nyq = 2 * v['px']
    o = {'nyquist_A': nyq}
    for r, m in reg.items():
        x = lr[m]
        o[r] = {'median': float(np.median(x)), 'q25': float(np.percentile(x, 25)), 'q75': float(np.percentile(x, 75)),
                'mean': float(x.mean()), 'frac_at_nyquist': float((x <= nyq + 0.01).mean())}
    out[k] = o
    mj = f"{v['job']} ({v['set']})"
    src = f'eval_rep1/viz/maps/locres_{k}.mrc ; out/s1b_locres_all.json'
    for r, s in o.items():
        if r == 'nyquist_A':
            continue
        for st in ('median', 'q25', 'q75', 'frac_at_nyquist'):
            rows.append([v['arm'], '1', mj, f'locres_{r}_{st}', f'{s[st]:.4f}', METH, src])
    rows.append([v['arm'], '1', mj, 'locres_peptide_atoms_mean', f"{o['peptide']['mean']:.4f}", METH, src])
    print(f"{k:14s} nyq {nyq:.2f} " + ' '.join(
        f"{r} {s['median']:.2f} [{s['q25']:.2f}-{s['q75']:.2f}] cap{s['frac_at_nyquist']:.2f}"
        for r, s in o.items() if r != 'nyquist_A'))

with open(f'{E}/out/s1b_rows.tsv', 'w', newline='') as f:
    csv.writer(f, delimiter='\t', lineterminator='\n').writerows([HEAD] + rows)
json.dump(out, open(f'{E}/out/s1b_stats.json', 'w'), indent=1)
allv = np.concatenate([np.array(v['atoms']['locres'])[np.isin(v['atoms']['chain'], list(CH[v['set']]))] for v in L.values()])
print('pooled atoms percentiles 1/2/5/50/95/98/99:', np.round(np.percentile(allv, [1, 2, 5, 50, 95, 98, 99]), 2))
