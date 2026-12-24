# Section 8 "peptide resolved" milestones from out/s8_pepq.json (plain python). Thresholds were chosen AFTER the analysis
# plan (the plan named the milestone but not a cut-off): peptide mean Q >= 0.55, 0.58, 0.60, and >= the published
# consensus map's own peptide Q (0.617, Section 2, same pipeline). Best-so-far peptide Q AUC vs GPU-h (0-47 GPU-h).
# Out: out/s8_pepq_milestones.json; appends s8_pepq_* rows to out/scores_long.tsv (replacing earlier s8_pepq_ rows).
# Argument 'refined' (PI 2026-12-03, both versions): peptide Q on each map's own Phenix-refined model (out/s8_pepq_refined.json,
# scripts/s8_rsr_prep.py -> s8_rsr_run.sh -> s8_refined_q.py); 'published' threshold = the published consensus map's
# refined-model peptide Q (out/s2_refined_q.json, 0.623); same thresholds otherwise. Out: out/s8_pepq_milestones_refined.json,
# rows s8r_pepq_* (the fixed-model s8_pepq_* rows are left as they are).
import json, sys
REF = 'refined' in sys.argv[1:]
if REF:
    d = json.load(open('out/s8_pepq_refined.json')); PUB = json.load(open('out/s2_refined_q.json'))['ref_consensus']['pep_q_mean']
else:
    d = json.load(open('out/s8_pepq.json')); PUB = json.load(open('out/s2_fit_q.json'))['ref_consensus']['pep_q_mean']
PFX = 's8r_pepq_' if REF else 's8_pepq_'
TH = [('0.55', 0.55), ('0.58', 0.58), ('0.60', 0.60), ('published', PUB)]
out, rows = {}, []
for arm in ('arm1', 'arm2', 'arm3'):
    c = sorted((v for v in d.values() if v['arm'] == arm), key=lambda v: v['h'])
    jobs = sorted((k for k, v in d.items() if v['arm'] == arm), key=lambda k: d[k]['h'])
    best, curve = 0, []
    for k in jobs:
        best = max(best, d[k]['pep_q']); curve.append((k, d[k]['h'], d[k]['gpuh'], d[k]['pep_q'], best))
    ms = {}
    for name, t in TH:
        hit = next((x for x in curve if x[3] >= t), None)
        ms[name] = {'job': hit[0], 'h': round(hit[1], 2), 'gpuh': round(hit[2], 2)} if hit else None
    xs = [0] + [x[2] for x in curve] + [47.0]; ys = [0] + [x[4] for x in curve]
    auc = sum(ys[i] * max(0, min(xs[i + 1], 47) - min(xs[i], 47)) for i in range(len(ys)))
    out[arm] = {'milestones': ms, 'best_pep_q': best, 'best_job': max(curve, key=lambda x: x[3])[0], 'auc_pepq_vs_gpuh_to47': auc,
                'curve': [dict(zip(('job', 'h', 'gpuh', 'pep_q', 'best'), x)) for x in curve]}
    for name, m in ms.items():
        rows.append([arm, '1', m['job'] if m else 'run', f'{PFX}first_ge_{name}_gpuh', f"{m['gpuh']:.2f}" if m else 'not_reached'])
        rows.append([arm, '1', m['job'] if m else 'run', f'{PFX}first_ge_{name}_h', f"{m['h']:.2f}" if m else 'not_reached'])
    rows.append([arm, '1', 'run', f'{PFX}auc_vs_gpuh_to47', f'{auc:.4f}'])
    rows.append([arm, '1', out[arm]['best_job'], f'{PFX}best_on_curve', f'{best:.4f}'])
    print(arm, json.dumps(ms), round(best, 3), out[arm]['best_job'], round(auc, 2))
out['published_pep_q'] = PUB
json.dump(out, open('out/s8_pepq_milestones_refined.json' if REF else 'out/s8_pepq_milestones.json', 'w'), indent=1)
L = [l for l in open('out/scores_long.tsv') if f'\t{PFX}' not in l]
if REF:
    M = 'peptide mean Q on the map\'s own Phenix-refined model (full-map RSR, amendment-2 settings), full map (h1+h2)/2 native grid; thresholds set post hoc, published = refined 0.623'
    SRC = 'scripts/s8_rsr_prep.py + s8_rsr_run.sh + s8_refined_q.py + s8_pepq_milestones.py refined ; out/s8_pepq_refined.json'
else:
    M = 'peptide (7S8L chain A) mean Q, full map (h1+h2)/2 native grid, rigid fit 3 A, both hands checked; thresholds set post hoc'
    SRC = 'scripts/s8_pepq.py + s8_pepq_milestones.py ; out/s8_pepq.json'
L += ['\t'.join(r + [M, SRC]) + '\n' for r in rows]
open('out/scores_long.tsv', 'w').writelines(L); print('rows', len(L) - 1, 'pepq', len(rows))
