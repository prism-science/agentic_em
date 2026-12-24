# Append section-2 Q-score rows from out/s2_fit_q.json to out/scores_long.tsv (replaces earlier q_/fit_/pep_ rows). Plain python.
import json, csv
E = 'eval_rep1'; T = f'{E}/out/scores_long.tsv'
D = json.load(open(f'{E}/out/s2_fit_q.json'))
rows = [r for r in csv.reader(open(T), delimiter='\t')]
head, rows = rows[0], [r for r in rows[1:] if not r[3].startswith(('q_', 'fit_', 'pep_', 'mm_', 'emringer'))]
M = 'deposited 7S8L rigid-body fit (fitmap res 3); Q-score Pintilie 2020 (0-2 A, sigma 0.6, 8 pts/shell) on (h1+h2)/2 native grid; scripts/s2_fit_q.py'
for k, v in D.items():
    mj = f"{v['job']} ({v['set']})"; src = f'eval_rep1/work/s2/{k}/full.mrc ; out/s2_fit_q.json'
    add = lambda m, x, meth=M: rows.append([v['arm'], '1', mj, m, f'{x:.4f}', meth, src])
    add('fit_start_to_fit_rmsd_A', v['fit']['start_to_fit_rmsd_A'])
    for c, x in v['q_chain'].items(): add(f'q_{c}', x)
    for c, x in v['q_chain_backbone'].items(): add(f'q_{c}_backbone', x)
    for r, x in v['pep_profile'].items():
        add(f'q_pep_{r}', x['all'])
        if x['sc'] is not None: add(f'q_pep_{r}_sidechain', x['sc'])
        add(f'q_pep_{r}_backbone', x['bb'])
    add('pep_q_contact_sidechains', v['pep_contact_sc']['q_mean'], M + '; side-chain atoms <= 4 A of receptor')
    add('pep_frac_inside_equal_volume', v['pep_inside_equal_volume']['frac'], 'figure map (make_figmaps.py); level enclosing 1.21 A^3/Da x mass of scored chains')
C = json.load(open(f'{E}/out/s2_cctbx.json')); R = json.load(open(f'{E}/out/s2_emringer.json'))
for k, v in D.items():
    mj = f"{v['job']} ({v['set']})"; c = C[k]
    MC = (f"cctbx map_model_cc/mtriage (= phenix.map_model_cc/mtriage), electron table, resolution {c['resolution_param']} A "
          f"(Section A corrected FSC), model {c['selection']} of rigid-fitted 7S8L, full map unfiltered; scripts/s2_cctbx.py")
    src = f'eval_rep1/work/s2/{k}/full.mrc ; out/s2_cctbx.json'
    for m in ('cc_mask', 'cc_volume', 'cc_peaks', 'cc_box', 'cc_main_chain', 'cc_side_chain'):
        note = '' if v['set'] == 'consensus' or m in ('cc_mask', 'cc_volume', 'cc_main_chain', 'cc_side_chain') else ' [local map: unmodelled density in box, not meaningful]'
        rows.append([v['arm'], '1', mj, f'mm_{m}', f"{c[m]:.4f}", MC + note, src])
    for ch, x in c['cc_per_chain'].items(): rows.append([v['arm'], '1', mj, f'mm_cc_chain_{ch}', f'{x:.4f}', MC, src])
    f = c['fsc_model_masked']
    rows.append([v['arm'], '1', mj, 'mm_fsc_model_05_masked', f"{f['d_fsc_model_05']:.4f}", MC, src])
    rows.append([v['arm'], '1', mj, 'mm_fsc_model_0143_masked', f"{f['d_fsc_model_0143']:.4f}", MC, src])
    sc = [l for l in R[k]['lines'] if 'EMRinger Score' in l]
    if sc: rows.append([v['arm'], '1', mj, 'emringer_score', f"{float(sc[0].split(':')[1]):.4f}",
                        'mmtbx.programs.emringer (= phenix.emringer) on unfiltered full map, rigid-fitted 7S8L (' + c['selection'] + '); scripts/s2_emringer.py',
                        f'eval_rep1/work/s2/{k}/emringer.log'])
csv.writer(open(T, 'w'), delimiter='\t', lineterminator='\n').writerows([head] + rows)
print(len(rows), 'rows')
