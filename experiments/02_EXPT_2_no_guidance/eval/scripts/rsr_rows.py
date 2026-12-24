"""EXPT_2: emit out/rsr_rows.tsv so the Phenix refinement results reach scores_long.tsv.

EXPT_1 writes rsr_* rows (rsr_d_fsc, rsr_cc_mask, rsr_cc_peptide, rsr_molprobity, rsr_clashscore,
rsr_fsc_work, rsr_fsc_free, rsr_pep_coord_error_A, rsr_pep_diff_vs_published_A,
rsr_pep_diff_vs_published_ratio) into its scores_long.tsv. EXPT_2 computed all of the same numbers
(out/rsr.json, section2_rsr.md) but never emitted rows, so Part 3 had ten EXPT_1-only metrics that
were really just missing plumbing. Metric names and the `method` string match EXPT_1's exactly.

Out: out/rsr_rows.tsv (merged by scripts/merge_rows.py)
Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/rsr_rows.py
"""
import csv, json, re
E = 'eval_rep1'
R = json.load(open(f'{E}/out/rsr.json'))
METHOD = 'criteria: out/section6_criteria.md amendment 2 (+2a, 2b); Phenix 2.3 RSR'
HEAD = ['arm', 'replicate', 'map_job', 'metric', 'value', 'method', 'source_file']
rows = []
for key, v in R['maps'].items():
    arm = 'published' if key.startswith('ref') else key.split('_')[0]
    job = 'EMD-24896' if key.startswith('ref') else key.split('_', 1)[1]
    o = v.get('overfit') or {}
    vals = {'rsr_d_fsc': v.get('d_fsc'), 'rsr_cc_mask': v.get('CC_mask'),
            'rsr_cc_peptide': v.get('CC_chain_A'), 'rsr_molprobity': v.get('molprobity_score'),
            'rsr_clashscore': v.get('clashscore'),
            'rsr_fsc_work': o.get('mean_fsc_work'), 'rsr_fsc_free': o.get('mean_fsc_free')}
    for m, x in vals.items():
        if x is not None:
            rows.append([arm, '1', job, m, f'{float(x):.4f}', METHOD, 'rsr.json'])
for key, d in (R.get('section2_vs_published') or {}).items():
    arm = key.split('_')[0]; job = key.split('_', 1)[1]
    for m, x in (('rsr_pep_diff_vs_published_A', d.get('diff_A')),
                 ('rsr_pep_coord_error_A', d.get('error_A')),
                 ('rsr_pep_diff_vs_published_ratio', d.get('ratio'))):
        if x is not None:
            rows.append([arm, '1', job, m, f'{float(x):.4f}', METHOD, 'rsr.json'])
rows.sort(key=lambda r: (r[3], r[0], r[2]))
with open(f'{E}/out/rsr_rows.tsv', 'w', newline='') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\n'); w.writerow(HEAD); w.writerows(rows)
print(f'wrote {E}/out/rsr_rows.tsv  {len(rows)} rows, {len({r[3] for r in rows})} metrics')
