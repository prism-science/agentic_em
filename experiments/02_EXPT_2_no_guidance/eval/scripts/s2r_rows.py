"""EXPT_2: emit out/s2r_rows.tsv -- the REFINED-tier peptide Q, which is the primary endpoint.

EXPT_1 writes `s2r_pep_q_refined_model` rows into its scores_long.tsv. EXPT_2 computed the same
numbers (out/s2_refined_q.json, section2.md) but never emitted rows, so Part 3 could not compare the
primary endpoint at all. Metric name, method string and source_file match EXPT_1's exactly; the
map_job carries the set tag, as every other EXPT_2 row does.

Out: out/s2r_rows.tsv (merged by scripts/merge_rows.py)
"""
import csv, json
E = 'eval_rep1'
Q = json.load(open(f'{E}/out/s2_refined_q.json'))
FULL = json.load(open(f'{E}/out/fullmaps.json'))
METHOD = ("Pintilie Q (s2_fit_q.py code) on the map's own Phenix-refined model (rsr_full.pdb), "
          "full = mean of half maps, unsharpened")
HEAD = ['arm', 'replicate', 'map_job', 'metric', 'value', 'method', 'source_file']
rows = []
for key, v in Q.items():
    q = v.get('pep_q_mean') if isinstance(v, dict) else v
    if q is None:
        continue
    if key.startswith('ref'):
        arm, job, st = 'published', 'EMD-24896', key.split('_', 1)[1]
    else:
        arm = key.split('_')[0]
        job = key.split('_', 1)[1]
        st = FULL.get(key, {}).get('set', 'consensus')
    rows.append([arm, '1', f'{job} ({st})', 's2r_pep_q_refined_model', f'{float(q):.4f}',
                 METHOD, 's2_refined_q.json'])
rows.sort(key=lambda r: (r[3], r[0], r[2]))
with open(f'{E}/out/s2r_rows.tsv', 'w', newline='') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\n'); w.writerow(HEAD); w.writerows(rows)
print(f'wrote {E}/out/s2r_rows.tsv  {len(rows)} rows')
