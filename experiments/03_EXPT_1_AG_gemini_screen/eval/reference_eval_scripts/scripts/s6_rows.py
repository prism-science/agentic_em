# Section 6 rows for out/scores_long.tsv (replaces earlier rows whose metric starts with 's6_'). Plain python.
import csv, json
O = 'eval_rep1/out'; T = f'{O}/scores_long.tsv'
rows = list(csv.reader(open(T), delimiter='\t')); head, rows = rows[0], [r for r in rows[1:] if not r[3].startswith('s6_')]
ld = lambda n: json.load(open(f'{O}/{n}'))
def add(arm, job, m, v, meth, src): rows.append([arm, '1', job, f's6_{m}', f'{v:.4f}' if isinstance(v, float) else str(v), meth, src])
M, R, C = ld('s6_claimA_maps.json'), ld('s6_repro.json'), ld('s6_confounders.json')
CR = 'criteria: out/section6_criteria.md'
for p, v in M['A_claim_J231']['pairs'].items():
    for k in ('site_ratio', 'focus_ratio', 'tmcore_ratio', 'frac_gt4sd_in_pocket'): add('arm1', 'J231 pools (claim A)', f'A_t1_{p}_{k}', v[k], CR, 's6_claimA_maps.json')
add('arm1', 'J392 control', 'A_t1_control_best_focus_ratio', M['A_control_J392']['best_by']['ctrlfocus_ratio']['value'], CR, 's6_claimA_maps.json')
for p, v in M['A_eqN']['pairs'].items(): add('arm1', 'J394/J240/J396', f'A_t3_{p}_site_ratio', v['site_ratio'], CR, 's6_claimA_maps.json')
for k, v in R.items():
    if not k.startswith('_'): add('arm1', k, f'A_t5t6_{k}_ari_pooled', v['ari_pooled'], CR, 's6_repro.json')
for n, v in C.items():
    for k, x in v.items():
        if not k.startswith('_'): add('arm1' if n.startswith('A') else 'arm3', n, f'{n}_t4_{k}_cramers_v', x['cramers_v'], CR, 's6_confounders.json')
B, BR = ld('s6_claimB_maps.json'), ld('s6_claimB_repro.json')
for k in ('tmd_ratio', 'frac_gt4sd_within4A_receptor'): add('arm3', 'J403 vs J404', f'B_t12_{k}', B[k], CR, 's6_claimB_maps.json')
add('arm3', 'J403/J404 halves', 'B_t7_ratio_rotation_over_spread', B['test7']['ratio_rotation_over_max_spread'], CR, 's6_claimB_maps.json')
for k, v in BR.items():
    add('arm3', k, f'B_t5t6_{k}_spearman', v['spearman_twist'], CR, 's6_claimB_repro.json'); add('arm3', k, f'B_t5t6_{k}_axis_angle_deg', v['axis_angle_deg'], CR, 's6_claimB_repro.json')
add('arm1', 'claim A', 'verdict_claimA', 'artifact', CR, 'out/section6.md'); add('arm3', 'claim B', 'verdict_claimB', 'ambiguous', CR, 'out/section6.md')
csv.writer(open(T, 'w'), delimiter='\t', lineterminator='\n').writerows([head] + rows)
print('rows', len(rows), 's6', sum(r[3].startswith('s6_') for r in rows))
