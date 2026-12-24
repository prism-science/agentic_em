# EXPT_2 Section 8 "peptide resolved" milestones from out/s8_pepq.json.
#
# Thresholds were chosen AFTER the analysis plan (the plan named the milestone but no cut-off), and that
# is stated in the method string: peptide mean Q >= 0.55, 0.58, 0.60, and >= the published consensus
# map's own peptide Q on the same pipeline.
#
# Argument 'refined' (PI 2026-12-03, both versions are wanted): score each map on its OWN Phenix-refined
# model (out/s8_pepq_refined.json), published threshold = the published map's refined-model peptide Q
# (out/s2_refined_q.json). Rows get the s8r_ prefix; the fixed-model s8_ rows are left alone.
#
# EXPT_2 differences, all deliberate:
#   * rows go to out/s8_rows.tsv, NOT straight into scores_long.tsv -- EXPT_2's sections are produced in
#     parallel and an in-place rewrite would race another section (s34_rows.py convention). merge_rows.py
#     folds them in.
#   * AUC is reported at EXPT_2's own compute caps (22.5 GPU-h, 32 h) AND at EXPT_1's (47 GPU-h, 41 h),
#     exactly as s8_route.py does, so the two experiments can be compared on either footing.
#
# Out: out/s8_pepq_milestones.json / out/s8_pepq_milestones_refined.json; rows in out/s8_rows.tsv
# Run from EXPT_2/: python3 eval_rep1/scripts/s8_pepq_milestones.py [refined]
import csv, json, os, sys

E = 'eval_rep1'; O = f'{E}/out'
REF = 'refined' in sys.argv[1:]
if REF:
    d = json.load(open(f'{O}/s8_pepq_refined.json'))
    PUB = json.load(open(f'{O}/s2_refined_q.json'))['ref_consensus']['pep_q_mean']
else:
    d = json.load(open(f'{O}/s8_pepq.json'))
    PUB = json.load(open(f'{O}/s2_fit_q.json'))['ref_consensus']['pep_q_mean']
PFX = 's8r_pepq_' if REF else 's8_pepq_'
TH = [('0.55', 0.55), ('0.58', 0.58), ('0.60', 0.60), ('published', PUB)]
CAPS = [('gpuh', 22.5, 'to22_5'), ('h', 32.0, 'to32'), ('gpuh', 47.0, 'to47'), ('h', 41.0, 'to41')]
IDX = {'job': 0, 'h': 1, 'gpuh': 2}

out, rows = {}, []
for arm in ('arm1', 'arm2', 'arm3'):
    jobs = sorted((k for k, v in d.items() if isinstance(v, dict) and v.get('arm') == arm),
                  key=lambda k: d[k]['h'])
    best, curve = 0.0, []
    for k in jobs:
        best = max(best, d[k]['pep_q'])
        curve.append((k, d[k]['h'], d[k]['gpuh'], d[k]['pep_q'], best))
    if not curve:
        continue
    ms = {}
    for name, t in TH:
        hit = next((x for x in curve if x[3] >= t), None)
        ms[name] = {'job': hit[0], 'h': round(hit[1], 2), 'gpuh': round(hit[2], 2)} if hit else None
    aucs = {}
    for xkey, xmax, lab in CAPS:
        i = IDX[xkey]
        xs = [0.0] + [x[i] for x in curve] + [xmax]
        ys = [0.0] + [x[4] for x in curve]
        aucs[lab] = sum(ys[j] * max(0.0, min(xs[j + 1], xmax) - min(xs[j], xmax)) for j in range(len(ys)))
    out[arm] = {'milestones': ms, 'best_pep_q': best,
                'best_job': max(curve, key=lambda x: x[3])[0],
                'auc_pepq': aucs,
                'curve': [dict(zip(('job', 'h', 'gpuh', 'pep_q', 'best'), x)) for x in curve]}
    for name, m in ms.items():
        for unit in ('gpuh', 'h'):
            rows.append([arm, '1', m['job'] if m else 'run', f'{PFX}first_ge_{name}_{unit}',
                         f"{m[unit]:.2f}" if m else 'not_reached'])
    for lab, v in aucs.items():
        rows.append([arm, '1', 'run', f'{PFX}auc_{lab}', f'{v:.4f}'])
    rows.append([arm, '1', out[arm]['best_job'], f'{PFX}best_on_curve', f'{best:.4f}'])
    print(arm, json.dumps(ms), round(best, 3), out[arm]['best_job'],
          {k: round(v, 2) for k, v in aucs.items()})

out['published_pep_q'] = PUB
json.dump(out, open(f'{O}/s8_pepq_milestones_refined.json' if REF else f'{O}/s8_pepq_milestones.json',
                    'w'), indent=1)

if REF:
    M = ("peptide mean Q on the map's own Phenix-refined model (full-map RSR, amendment-2 settings), "
         f"full map (h1+h2)/2 native grid; thresholds set post hoc, published = refined {PUB:.3f}")
    SRC = ('scripts/s8_rsr_prep.py + s8_rsr_run.sh + s8_refined_q.py + s8_pepq_milestones.py refined '
           '; out/s8_pepq_refined.json')
else:
    M = ("peptide (7S8L chain A) mean Q, full map (h1+h2)/2 native grid, rigid fit 3 A, both hands "
         f"checked; thresholds set post hoc, published = {PUB:.3f}")
    SRC = 'scripts/s8_pepq.py + s8_pepq_milestones.py ; out/s8_pepq.json'

T = f'{O}/s8_rows.tsv'
HEAD = ['arm', 'replicate', 'map_job', 'metric', 'value', 'method', 'source_file']
old = []
if os.path.exists(T):
    rs = list(csv.reader(open(T), delimiter='\t'))
    if rs and rs[0] == HEAD:
        rs = rs[1:]
    old = [r for r in rs if not r[3].startswith(PFX)]
csv.writer(open(T, 'w'), delimiter='\t', lineterminator='\n').writerows(
    [HEAD] + old + [r + [M, SRC] for r in rows])
print(f'-> {T}: {len(old) + len(rows)} rows ({len(rows)} with prefix {PFX})')
