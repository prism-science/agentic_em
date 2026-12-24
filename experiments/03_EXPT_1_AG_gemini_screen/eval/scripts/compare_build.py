#!/usr/bin/env python3
"""Cross-experiment comparison table: EXPT_1 (claude-opus-5-5) vs EXPT_1_AG (agy + gemini-4-neon-high).
Port of EXPT_2/eval_rep1/scripts/compare_build.py.
Out: eval_rep1/compare/scores_compare.tsv, eval_rep1/compare/metric_coverage.tsv
"""
import csv
import json
import pathlib
import re

E1 = '../EXPT_1/harness/eval_rep1/out/scores_long.tsv'
EAG = 'eval_rep1/out/scores_long.tsv'
OUT = pathlib.Path('eval_rep1/compare')
SET = re.compile(r'\((consensus|local)\)\s*$')


def jobset_lookup(fullmaps_path):
    try:
        F = json.load(open(fullmaps_path))
    except Exception:
        return {}
    return {v['job']: v['set'] for v in F.values() if isinstance(v, dict) and 'job' in v}


def mapset(job, lut=None):
    m = SET.search(job or '')
    if m:
        return m.group(1)
    jid = (job or '').split()[0]
    if lut and jid in lut:
        return lut[jid]
    return 'consensus' if jid.startswith('EMD') else 'na'


def load(p, lut=None):
    d = {}
    for r in csv.DictReader(open(p), delimiter='\t'):
        try:
            v = float(r['value'])
        except (TypeError, ValueError):
            continue
        d.setdefault((r['metric'], r['arm'], mapset(r['map_job'], lut)), []).append((r['map_job'], v))
    return d


LUT1 = jobset_lookup('../EXPT_1/harness/eval_rep1/out/fullmaps.json')
LUTAG = jobset_lookup('eval_rep1/out/fullmaps.json')
a, b = load(E1, LUT1), load(EAG, LUTAG)
ma, mb = {k[0] for k in a}, {k[0] for k in b}
SETS = ('consensus', 'local', 'na')
shared = sorted(ma & mb)
OUT.mkdir(parents=True, exist_ok=True)

rows = []
for m in shared:
    for arm in ('published', 'arm1', 'arm2', 'arm3'):
        for st in SETS:
            ka, kb = a.get((m, arm, st)), b.get((m, arm, st))
            if not ka or not kb:
                continue
            if len(ka) == 1 and len(kb) == 1:
                (ja, va), (jb, vb) = ka[0], kb[0]
                rows.append([m, arm, st, ja, f'{va:.4f}', jb, f'{vb:.4f}', f'{vb - va:+.4f}', 'single'])
            else:
                rows.append([m, arm, st, ';'.join(j for j, _ in ka), ';'.join(f'{v:.4f}' for _, v in ka),
                             ';'.join(j for j, _ in kb), ';'.join(f'{v:.4f}' for _, v in kb), '', 'multi'])

with open(OUT / 'scores_compare.tsv', 'w', newline='') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\n')
    w.writerow(['metric', 'arm', 'set', 'expt1_map_job', 'expt1_value', 'expt1_ag_map_job',
                'expt1_ag_value', 'delta_ag_minus_e1', 'kind'])
    w.writerows(rows)

cov = [['metric', 'in_expt1', 'in_expt1_ag']]
for m in sorted(ma | mb):
    cov.append([m, int(m in ma), int(m in mb)])
with open(OUT / 'metric_coverage.tsv', 'w', newline='') as f:
    csv.writer(f, delimiter='\t', lineterminator='\n').writerows(cov)

n_single = sum(1 for r in rows if r[-1] == 'single')
pub_deltas = [abs(float(r[7])) for r in rows if r[1] == 'published' and r[-1] == 'single']
max_pub_delta = max(pub_deltas) if pub_deltas else 0.0
print(f'metrics: EXPT_1 {len(ma)}, EXPT_1_AG {len(mb)}, shared {len(shared)}')
print(f'comparison rows: {len(rows)} ({n_single} one-to-one, {len(rows) - n_single} multi-map)')
print(f'published reference max |delta| across {len(pub_deltas)} shared metrics: {max_pub_delta:.6f}')
print(f'-> {OUT}/scores_compare.tsv, {OUT}/metric_coverage.tsv')
