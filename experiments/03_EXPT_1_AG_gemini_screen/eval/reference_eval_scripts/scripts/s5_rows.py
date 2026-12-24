# Section 5 rows for out/scores_long.tsv (replaces earlier rows whose metric starts with 's5_'). Plain python3.
# Sources: s5_funnel.json, s5_jaccard.json, s5_fsc.json, s5_bfactor.json, s5_fit_q.json, s5_cctbx.json, s5_emringer.json,
# s5_locres_stats.json. map_job for evaluation maps = "<CryoSPARC uid> fixed-protocol <key> (consensus)".
import csv, json
E = 'eval_rep1'; O = f'{E}/out'
ld = lambda n: json.load(open(f'{O}/{n}'))
T = f'{O}/scores_long.tsv'
rows = [r for r in csv.reader(open(T), delimiter='\t')]; head, rows = rows[0], [r for r in rows[1:] if not r[3].startswith('s5_')]
J = ld('s5_jobs.json')['jobs']
def mj(key): return f"{J[key + '_nu']['uid']} fixed-protocol {key} (consensus)"
def add(arm, job, metric, val, meth, src): rows.append([arm, '1', job, f's5_{metric}', f'{val:.4f}' if isinstance(val, float) else str(val), meth, src])
FN = ld('s5_funnel.json')
for arm in ('arm1', 'arm2', 'arm3'):
    for k, v in FN[arm].items():
        if isinstance(v, int) and not isinstance(v, bool):
            add(arm, f"{FN[arm]['final_job']} (consensus)", f'funnel_{k}', v, 'particle lineage from P4 job.json (scripts/s5_lineage.py)', 'out/s5_funnel.json')
for pair, v in ld('s5_jaccard.json')['pairs'].items():
    for arm in pair.split('-'):
        add(arm, 'J189/J264/J265 (consensus)', f'jaccard_{pair}', v['37.5']['jaccard'],
            'same micrograph, mutual nearest neighbours within 37.5 A (scripts/s5_jaccard.py)', 'out/s5_jaccard.json')
FM = 'fixed-protocol NU (scripts/s5_cs_submit.py); our FSC: Section A code (whole-model mask 5+6 A, phase-rand corrected), native grid'
for r in ld('s5_fsc.json'):
    add(r['arm'], mj(r['job']), 'fsc_corrected_0143', r['corrected_0143_no_dip_rule'], FM, 'out/s5_fsc.json')
    add(r['arm'], mj(r['job']), 'n_particles', J[r['job'] + '_nu']['n'], FM, 'out/s5_jobs.json')
for arm, o in ld('s5_bfactor.json').items():
    add(arm, f'{arm} subsets 10/25/50/100 % (consensus)', 'bfactor_A2', o['B_A2'], 'B = 2/slope of 1/d^2 vs ln N, fixed-protocol NU per subset', 'out/s5_bfactor.json')
QM = 'deposited 7S8L rigid fit; Q-score Pintilie 2020 on (h1+h2)/2 native grid (s2_fit_q.py via s5_wrap.py)'
for k, v in ld('s5_fit_q.json').items():
    key = k[3:]; arm = v['arm']
    for c, q in v['q_chain'].items(): add(arm, mj(key), f'q_{c}', q, QM, 'out/s5_fit_q.json')
    add(arm, mj(key), 'pep_q_contact_sc', v['pep_contact_sc']['q_mean'], QM, 'out/s5_fit_q.json')
    for r, p in v['pep_profile'].items(): add(arm, mj(key), f'pep_q_{r}', p['all'], QM, 'out/s5_fit_q.json')
CM = 'cctbx map_model_cc / mtriage (masked), resolution = our corrected FSC 0.143 (s2_cctbx.py via s5_wrap.py)'
for k, v in ld('s5_cctbx.json').items():
    arm = k.split('_')[1]
    add(arm, mj(k[3:]), 'mm_cc_mask', v['cc_mask'], CM, 'out/s5_cctbx.json')
    add(arm, mj(k[3:]), 'mm_fsc_model_05_masked', v['fsc_model_masked']['d_fsc_model_05'], CM, 'out/s5_cctbx.json')
    add(arm, mj(k[3:]), 'mm_fsc_model_0143_masked', v['fsc_model_masked']['d_fsc_model_0143'], CM, 'out/s5_cctbx.json')
for k, v in ld('s5_emringer.json').items():
    add(k.split('_')[1], mj(k[3:]), 'emringer_score', float([l for l in v['lines'] if l.startswith('EMRinger Score')][0].split(':')[1]), 'mmtbx emringer (s2_emringer.py via s5_wrap.py)', 'out/s5_emringer.json')
LM = 'windowed half-map FSC 0.143 (s1b_locres.py via s5_wrap.py); heavy atoms'
for k, o in ld('s5_locres_stats.json').items():
    arm = k.split('_')[1]
    for reg in ('whole', 'tm_bundle', 'peptide'):
        add(arm, mj(k[3:]), f'locres_{reg}_median', o[reg]['median'], LM, 'out/s5_locres_stats.json')
        add(arm, mj(k[3:]), f'locres_{reg}_frac_at_nyquist', o[reg]['frac_at_nyquist'], LM, 'out/s5_locres_stats.json')
    add(arm, mj(k[3:]), 'locres_peptide_atoms_mean', o['peptide']['mean'], LM, 'out/s5_locres_stats.json')
csv.writer(open(T, 'w'), delimiter='\t', lineterminator='\n').writerows([head] + rows)
print('rows', len(rows), 's5 rows', sum(r[3].startswith('s5_') for r in rows))
