# Sections 3-4 rows for out/scores_long.tsv (replaces earlier rows whose metric starts with 's3_' or 's4_'). Plain python.
# Sources: out/s34_maps.json (scripts/s34_maps.py), out/s34_orient.json (scripts/s34_orient.py).
import csv, json
E = 'eval_rep1'; O = f'{E}/out'; T = f'{O}/scores_long.tsv'
rows = list(csv.reader(open(T), delimiter='\t')); head, rows = rows[0], [r for r in rows[1:] if not r[3].startswith(('s3_', 's4_'))]
M = json.load(open(f'{O}/s34_maps.json')); OR = json.load(open(f'{O}/s34_orient.json'))
def add(arm, job, metric, val, meth, src): rows.append([arm, '1', job, metric, f'{val:.4f}' if isinstance(val, float) else str(val), meth, src])
DM = 'masked cone FSC (20 deg, 3072 axes; mask as Section A); crossings searched from 10 A (scripts/s34_maps.py)'
for k, r in M.items():
    mj = f"{r['job']} ({r['set']})"
    for w in ('dir_mask', 'dir_peptide'):
        tag = 'mask' if w == 'dir_mask' else 'pepwin'
        for m in ('dir_best_0143', 'dir_worst_0143', 'dir_p05_0143', 'dir_p95_0143', 'dir_median_0143', 'dir_p05_05', 'dir_p95_05',
                  'sphericity_05', 'sphericity_0143', 'cfar', 'frac_dirs_at_nyquist_0143', 'global_masked_0143'):
            add(r['arm'], mj, f's3_{tag}_{m}', r[w][m], DM + ('' if w == 'dir_mask' else '; peptide window /A 8 A + 6 A'), 'out/s34_maps.json')
    for reg in ('peptide', 'tm_bundle'):
        add(r['arm'], mj, f's3_smear_elongation_{reg}', r['smearing'][reg]['elongation'], 'density second moment within 1.6 A of atoms, 3 A low-pass', 'out/s34_maps.json')
    for tag, o in r['noise'].items():
        for m, v in o.items(): add(r['arm'], mj, f's4_{tag}_{m}', v, f'noise = (h1-h2)/2; mask d<=5 A, solvent d>=20 A from any atom; {tag}', 'out/s34_maps.json')
for k, o in OR.items():
    if k.startswith('_'): continue
    c = o['chosen']; arm = k.split('_')[0]; job = M[k]['job'] + ' (' + M[k]['set'] + ')'
    for m, v in o[c].items(): add(arm, job, f's3_orient_{m}', v, f'CryoSPARC poses, view = pose matrix {c} 3 (data-checked), membrane frame (scripts/s34_orient.py)', 'out/s34_orient.json')
csv.writer(open(T, 'w'), delimiter='\t', lineterminator='\n').writerows([head] + rows)
print('rows', len(rows), 's3/s4 rows', sum(r[3].startswith(('s3_', 's4_')) for r in rows))
