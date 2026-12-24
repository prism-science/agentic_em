# EXPT_2 Section 5 local-resolution statistics.
#
# WHY THIS FILE EXISTS: EXPT_1's s5_rows.py consumes out/s5_locres_stats.json, but EXPT_1's s5_wrap.py
# has no branch that writes it -- the stats step was run by hand there and never committed. This is that
# step, made reproducible. The MATH IS s1b_stats.py's, unchanged, so the Section 5 evaluation maps and
# the Section 1b scoring maps are on one scale; the only differences are the input file, the output file,
# and that nothing is appended to a rows TSV (s5_rows.py owns Section 5's rows).
#
# All five Section 5 keys are consensus maps, so the chain set is RABCDE throughout.
#
# Run from EXPT_2/:  python3 eval_rep1/scripts/s5_locres_stats.py   -> out/s5_locres_stats.json
import json

import numpy as np

E = 'eval_rep1'
L = json.load(open(f'{E}/out/s5_locres_all.json'))
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
CH = {'consensus': 'RABCDE', 'local': 'RA'}

out = {}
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
    o = {'nyquist_A': nyq, 'arm': v['arm'], 'job': v['job'], 'set': v['set']}
    for r, m in reg.items():
        x = lr[m]
        o[r] = {'median': float(np.median(x)), 'q25': float(np.percentile(x, 25)),
                'q75': float(np.percentile(x, 75)), 'mean': float(x.mean()),
                'frac_at_nyquist': float((x <= nyq + 0.01).mean())}
    out[k] = o
    print(f"{k:14s} nyq {nyq:.2f} " + ' '.join(
        f"{r} {s['median']:.2f} [{s['q25']:.2f}-{s['q75']:.2f}] cap{s['frac_at_nyquist']:.2f}"
        for r, s in o.items() if isinstance(s, dict)))

json.dump(out, open(f'{E}/out/s5_locres_stats.json', 'w'), indent=1)
print(f'\n-> {E}/out/s5_locres_stats.json')
