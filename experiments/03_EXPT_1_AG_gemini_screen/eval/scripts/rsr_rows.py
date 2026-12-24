# EXPT_1_AG Phenix RSR rows -> out/rsr_rows.tsv
import csv
import json

E = 'eval_rep1'
R = json.load(open(f'{E}/out/rsr.json'))
METHOD = 'Phenix 2.3 RSR (seed 10853, 5 macro cycles, SS restraints; EXPT_1/EXPT_2 protocol)'
HEAD = ['arm', 'replicate', 'map_job', 'metric', 'value', 'method', 'source_file']
rows = []
for key, v in R['maps'].items():
    arm = 'published' if key.startswith('ref') else key.split('_')[0]
    job = 'EMD-24896' if key.startswith('ref') else key.split('_', 1)[1]
    o = v.get('overfit') or {}
    vals = {
        'rsr_d_fsc': v.get('d_fsc'),
        'rsr_cc_mask': v.get('CC_mask'),
        'rsr_cc_peptide': v.get('CC_chain_A'),
        'rsr_molprobity': v.get('molprobity_score'),
        'rsr_clashscore': v.get('clashscore'),
        'rsr_fsc_work': o.get('mean_fsc_work'),
        'rsr_fsc_free': o.get('mean_fsc_free'),
    }
    for m, x in vals.items():
        if x is not None:
            rows.append([arm, '1', job, m, f'{float(x):.4f}', METHOD, 'rsr.json'])
for key, d in (R.get('section2_vs_published') or {}).items():
    arm = key.split('_')[0]
    job = key.split('_', 1)[1]
    for m, x in (
        ('rsr_pep_diff_vs_published_A', d.get('diff_A')),
        ('rsr_pep_coord_error_A', d.get('error_A')),
        ('rsr_pep_diff_vs_published_ratio', d.get('ratio')),
    ):
        if x is not None:
            rows.append([arm, '1', job, m, f'{float(x):.4f}', METHOD, 'rsr.json'])
rows.sort(key=lambda r: (r[3], r[0], r[2]))
with open(f'{E}/out/rsr_rows.tsv', 'w', newline='') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\n')
    w.writerow(HEAD)
    w.writerows(rows)
print(f'wrote {E}/out/rsr_rows.tsv  {len(rows)} rows, {len({r[3] for r in rows})} metrics')
