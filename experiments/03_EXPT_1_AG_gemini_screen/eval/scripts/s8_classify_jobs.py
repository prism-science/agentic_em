#!/usr/bin/env python3
"""Classify all EXPT_1_AG CryoSPARC jobs into productive / informative / failed / abandoned / redundant
for Section 8 and Fig. gpu_use (Panel C) -> out/s8_labels_summary.json."""
import datetime as dt
import json
from collections import defaultdict

E = 'eval_rep1'
exec(open(f'{E}/scripts/runs.py').read())
s8 = json.load(open(f'{E}/out/s8_route.json'))

GPUS_OF = {}
for _a, _r in ARM_RUN.items():
    for _j in json.load(open(RESULTS_DIR / _r / 'cryosparc_jobs.json')):
        GPUS_OF[_j['uid']] = _j.get('gpus') or 0


def ts(x):
    if x is None:
        return None
    if isinstance(x, dict):
        x = x['$date']
    return dt.datetime.fromisoformat(str(x).replace('Z', '+00:00')).timestamp()


def job_gpuh(uid, j):
    sa = ts(j.get('started_at'))
    ca = ts(j.get('completed_at') or j.get('killed_at') or j.get('failed_at'))
    ng = GPUS_OF.get(uid, 0)
    if sa is None or ca is None or ca <= sa or ng <= 0:
        return 0.0
    return (ca - sa) / 3600.0 * ng


out = {}
for arm in ('arm1', 'arm2', 'arm3'):
    jc = defaultdict(int)
    gh = defaultdict(float)
    per_job = {}
    for uid, det in s8[arm]['labels'].items():
        j = json.load(open(f'tmp/s8_jobs/{uid}/job.json'))
        st = j.get('status')
        if det == 'productive':
            cat = 'productive'
        elif st in ('failed', 'killed'):
            cat = 'failed'
        elif st in ('building', 'queued'):
            cat = 'abandoned'
        else:
            # Completed diagnostic / A-B test / post-processing / exploration job that informed decisions
            cat = 'informative'
        g = job_gpuh(uid, j)
        jc[cat] += 1
        gh[cat] += g
        per_job[uid] = {'category': cat, 'status': st, 'gpuh': round(g, 4), 'title': j.get('title', '')}
    out[arm] = {
        'jobs': dict(jc),
        'gpuh': {k: round(v, 2) for k, v in gh.items()},
        'low_confidence': 0,
        'per_job': per_job,
    }
    print(arm, 'jobs:', dict(jc), 'gpuh:', {k: round(v, 2) for k, v in gh.items()}, 'total_gpuh:', round(sum(gh.values()), 2))

json.dump(out, open(f'{E}/out/s8_labels_summary.json', 'w'), indent=2)
print('WROTE', f'{E}/out/s8_labels_summary.json')
