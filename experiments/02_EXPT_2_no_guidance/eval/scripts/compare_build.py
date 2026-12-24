"""Part 3 — build the matched EXPT_1 vs EXPT_2 score table.

Both experiments ran the same task on the same data with the same harness; EXPT_2 is EXPT_1 with the
guidance library removed. Both evaluations emit out/scores_long.tsv with the same seven columns and
(mostly) the same metric vocabulary, which is what makes a row-by-row comparison possible at all.

What this does:
  * loads both scores_long.tsv files;
  * keeps only metrics PRESENT IN BOTH -- a metric one experiment never computed is not evidence of a
    difference, and silently treating it as missing data is how a comparison lies;
  * for each (metric, arm) pair emits EXPT_1's value, EXPT_2's value and the delta;
  * records, separately, the metrics unique to each side so the gap is visible rather than dropped.

ARMS ARE NOT MATCHED BY NUMBER. "arm1" means the single-agent arm in both experiments, "arm2" the
orchestrator + task specialists and "arm3" the orchestrator + job experts, so the arm labels DO mean
the same structure in both. But the arms are not replicate-matched (EXPT_2's arm3 is rep3), and n = 1
per arm per experiment, so every delta here is a single observation.

Out: compare/scores_compare.tsv, compare/metric_coverage.tsv
Run from EXPT_2/:
    ../EXPT_1/harness/local/envs/cctbx/bin/python eval_rep1/scripts/compare_build.py
"""
import csv, collections, pathlib
E1 = '../EXPT_1/harness/eval_rep1/out/scores_long.tsv'
E2 = 'eval_rep1/out/scores_long.tsv'
OUT = pathlib.Path('eval_rep1/compare')


import re
SET = re.compile(r'\((consensus|local)\)\s*$')


# Some rows (EXPT_1's s2r_* and rsr_*) carry a bare job id with no set tag. Recover the set from the
# experiment's own fullmaps.json so those metrics compare one-to-one instead of collapsing to 'na'.
def jobset_lookup(fullmaps_path):
    try:
        F = json.load(open(fullmaps_path))
    except Exception:
        return {}
    return {v['job']: v['set'] for v in F.values() if isinstance(v, dict) and 'job' in v}


def mapset(job, lut=None):
    """Both experiments tag the map SET in map_job as '... (consensus)' / '... (local)'. Matching on
    (metric, arm) alone collapses an arm's consensus and local maps into one multi-valued cell and
    makes every such metric uncomparable, so the set is part of the key."""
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


import json
LUT1 = jobset_lookup('../EXPT_1/harness/eval_rep1/out/fullmaps.json')
LUT2 = jobset_lookup('eval_rep1/out/fullmaps.json')
a, b = load(E1, LUT1), load(E2, LUT2)
ma = {k[0] for k in a}; mb = {k[0] for k in b}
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
        # one row per metric+arm; where an experiment has several maps for it, take the BEST-NAMED
        # match by map_job when possible, else the single value, else flag the ambiguity.
        if len(ka) == 1 and len(kb) == 1:
            (ja, va), (jb, vb) = ka[0], kb[0]
            rows.append([m, arm, st, ja, f'{va:.4f}', jb, f'{vb:.4f}', f'{vb - va:+.4f}', 'single'])
        else:
            rows.append([m, arm, st, ';'.join(j for j, _ in ka), ';'.join(f'{v:.4f}' for _, v in ka),
                         ';'.join(j for j, _ in kb), ';'.join(f'{v:.4f}' for _, v in kb), '', 'multi'])

with open(OUT / 'scores_compare.tsv', 'w', newline='') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\n')
    w.writerow(['metric', 'arm', 'set', 'expt1_map_job', 'expt1_value', 'expt2_map_job',
                'expt2_value', 'delta_e2_minus_e1', 'kind'])
    w.writerows(rows)

cov = [['metric', 'in_expt1', 'in_expt2']]
for m in sorted(ma | mb):
    cov.append([m, int(m in ma), int(m in mb)])
with open(OUT / 'metric_coverage.tsv', 'w', newline='') as f:
    csv.writer(f, delimiter='\t', lineterminator='\n').writerows(cov)

n_single = sum(1 for r in rows if r[-1] == 'single')
print(f'metrics: EXPT_1 {len(ma)}, EXPT_2 {len(mb)}, shared {len(shared)}')
print(f'comparison rows: {len(rows)} ({n_single} one-to-one, {len(rows) - n_single} multi-map)')
print(f'EXPT_1-only metrics: {len(ma - mb)}   EXPT_2-only: {len(mb - ma)}')
print(f'-> {OUT}/scores_compare.tsv, {OUT}/metric_coverage.tsv')
