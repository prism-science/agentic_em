#!/usr/bin/env python3
"""EXPT_1_AG Section 5 rows -> out/s5_rows.tsv (merged by merge_rows.py)."""
import csv
import json
import os

E = 'eval_rep1'
O = f'{E}/out'
T = f'{O}/s5_rows.tsv'
HEAD = ['arm', 'replicate', 'map_job', 'metric', 'value', 'method', 'source_file']
ld = lambda n: json.load(open(f'{O}/{n}'))
rows = []
J = ld('s5_jobs.json')['jobs']
mj = lambda key: f"{J[key + '_nu']['uid']} fixed-protocol {key} (consensus)"


def add(arm, job, metric, val, meth, src):
    rows.append([arm, '1', job, f's5_{metric}',
                 f'{val:.4f}' if isinstance(val, float) else str(val), meth, src])


FN = ld('s5_funnel.json')
for arm in ('arm1', 'arm2', 'arm3'):
    for k, v in FN[arm].items():
        if isinstance(v, int) and not isinstance(v, bool):
            add(arm, f"{FN[arm]['final_job']} (consensus)", f'funnel_{k}', v,
                'particle lineage from P4 job.json (scripts/s5_funnel.py)', 'out/s5_funnel.json')

JLAB = '/'.join(FN[a]['final_job'] for a in ('arm1', 'arm2', 'arm3')) + ' (consensus)'
for pair, v in ld('s5_jaccard.json')['pairs'].items():
    for arm in pair.split('-'):
        add(arm, JLAB, f'jaccard_{pair}', v['37.5']['jaccard'],
            'same micrograph, mutual nearest neighbours within 37.5 A (scripts/s5_jaccard.py)',
            'out/s5_jaccard.json')

FM = ('fixed-protocol NU (scripts/s5_cs_submit.py); our FSC: Section A code '
      '(whole-model mask 5+6 A, phase-rand corrected), native grid')
for r in ld('s5_fsc.json'):
    add(r['arm'], mj(r['job']), 'fsc_corrected_0143', r['corrected_0143_no_dip_rule'], FM, 'out/s5_fsc.json')
    add(r['arm'], mj(r['job']), 'n_particles', J[r['job'] + '_nu']['n'], FM, 'out/s5_jobs.json')

for arm, o in ld('s5_bfactor.json').items():
    add(arm, f'{arm} subsets 10/25/50/100 % (consensus)', 'bfactor_A2', o['B_A2'],
        'B = 2/slope of 1/d^2 vs ln N, fixed-protocol NU per subset', 'out/s5_bfactor.json')
    add(arm, f'{arm} equal-N ({o["equal_N"]:,}) (consensus)', 'fsc_at_equal_N', o['res_at_equal_N_A'],
        FM, 'out/s5_bfactor.json')

if os.path.exists(f'{O}/s5_fit_q.json'):
    QM = 'deposited 7S8L rigid fit; Q-score Pintilie 2020 on (h1+h2)/2 native grid'
    for k, v in ld('s5_fit_q.json').items():
        key = k[3:]; arm = v['arm']
        for c, q in v['q_chain'].items():
            add(arm, mj(key), f'q_{c}', q, QM, 'out/s5_fit_q.json')
        add(arm, mj(key), 'pep_q_contact_sc', v['pep_contact_sc']['q_mean'], QM, 'out/s5_fit_q.json')
        for r, p in v['pep_profile'].items():
            add(arm, mj(key), f'pep_q_{r}', p['all'], QM, 'out/s5_fit_q.json')

csv.writer(open(T, 'w'), delimiter='\t', lineterminator='\n').writerows([HEAD] + rows)
print('wrote', T, len(rows), 'rows')
