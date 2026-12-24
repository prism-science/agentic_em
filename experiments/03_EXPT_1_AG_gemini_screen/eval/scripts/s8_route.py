#!/usr/bin/env python3
"""EXPT_1_AG Section 8 (route quality, deterministic parts) -> out/s8_route.json, out/s8_rows.tsv."""
import collections
import csv
import datetime as dt
import json
import os
import sys
import numpy as np

E = 'eval_rep1'
T = 'tmp/s8_jobs'
exec(open('eval_rep1/scripts/runs.py').read())

# Deliverable jobs per arm directly from harness/results/analysis/<run>.json (uids in deliverables/ filenames)
DELIV = {}
for a, r in ARM_RUN.items():
    an = json.load(open(RESULTS_DIR / 'analysis' / f'{r}.json'))
    DELIV[a] = sorted(set(an['convergence']['deliverable_jobs']))

TIER = 'produced' if 'produced' in sys.argv[1:] else 'delivered'
if TIER == 'produced':
    _pr = json.load(open('eval_rep1/out/s8_produced.json'))
    for _a in DELIV:
        DELIV[_a] = sorted(set(DELIV[_a]) | {x['uid'] for x in _pr[_a]['undelivered_better_than_delivered']})

# Main consensus + local + state maps for critical path / final-map GPU-h
MAPS = {
    'arm1': ['J899', 'J924', 'J954', 'J955', 'J956', 'J957', 'J958', 'J959', 'J960'],
    'arm2': ['J1034', 'J1038', 'J1052', 'J1054', 'J1055', 'J1056'],
    'arm3': ['J1039', 'J1047', 'J1104', 'J1105', 'J1106', 'J1107'],
}
CONS_LOCAL = {
    'arm1': ['J899', 'J924'],
    'arm2': ['J1034', 'J1038'],
    'arm3': ['J1039', 'J1047'],
}

ST = json.load(open(RESULTS_DIR / 'state.json'))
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


def res0143(fi):
    for key in ('fsc_autotight_noisesub', 'fsc_autotight', 'fsc_loosemask'):
        c = fi.get(key)
        if c:
            N, ps = fi['N'], fi['psize']
            f = np.arange(len(c)) / (N * ps)
            for k in range(1, len(c)):
                if c[k] < 0.143:
                    return float(1 / (f[k - 1] + (c[k - 1] - 0.143) / (c[k - 1] - c[k]) * (f[k] - f[k - 1])))
            return float(1 / f[-1])
    return None


def fsc_of(j):
    for o in (j['spec'].get('outputs') or {}).values():
        fi = ((o or {}).get('latest_summary_stats') or {}).get('fsc_info')
        if fi:
            return res0143(fi)
    return None


arm_of = {l.split('\t')[0]: l.split('\t')[1].strip() for l in open(f'{T}/jobtable.tsv') if l.strip()}
os.makedirs(f'{E}/work/s8', exist_ok=True)
out, rows = {}, []

for arm in ('arm1', 'arm2', 'arm3'):
    run = ST['runs'][ARM_RUN[arm]]
    t0 = ts(run['started'])
    J = {}
    for u, a in arm_of.items():
        if a != arm:
            continue
        j = json.load(open(f'{T}/{u}/job.json'))
        s = ts(j.get('started_at'))
        e = ts(j.get('completed_at')) or ts(j.get('killed_at')) or ts(j.get('failed_at'))
        inp = {k: sorted(f"{c['job_uid']}.{c['output']}" for c in v.get('connections', []))
               for k, v in (j['spec'].get('inputs') or {}).items()}
        g = int(GPUS_OF.get(u, 0))
        J[u] = {
            'type': j['spec']['type'], 'status': str(j.get('status')), 'title': j.get('title', ''),
            'inputs': inp, 'parents': sorted({x.split('.')[0] for v in inp.values() for x in v}),
            'params': j['spec'].get('params') or {}, 'start': s, 'end': e, 'done': ts(j.get('completed_at')),
            'created': ts(j.get('created_at')), 'gpus': g,
            'gpuh': g * (e - s) / 3600 if s and e and e > s else 0.0,
            'res': fsc_of(j) if j.get('completed_at') else None,
        }

    def anc(us):
        seen, st = set(), list(us)
        while st:
            u = st.pop()
            if u in seen or u not in J:
                continue
            seen.add(u)
            st += J[u]['parents']
        return seen

    prod = anc(DELIV[arm])
    prod_cl = anc(CONS_LOCAL[arm])
    kids = collections.defaultdict(list)
    for u, v in J.items():
        for p in v['parents']:
            kids[p].append(u)
    lab, sig = {}, {}
    for u in sorted(J, key=lambda x: (J[x]['created'] or 0)):
        v = J[u]
        if u in prod:
            lab[u] = 'productive'
            continue
        if 'fail' in v['status'] or 'kill' in v['status']:
            lab[u] = 'failed'
            continue
        key = (v['type'], json.dumps(v['inputs'], sort_keys=True),
               json.dumps({k: x for k, x in v['params'].items() if k != 'random_seed'}, sort_keys=True, default=str))
        if key in sig:
            lab[u] = 'redundant'
            continue
        sig[key] = u
        lab[u] = 'exploration_or_abandoned'

    memo = {}
    def depth(u):
        if u in memo:
            return memo[u]
        memo[u] = 1 + max([depth(p) for p in J[u]['parents'] if p in prod], default=0)
        return memo[u]

    cp_jobs = max(depth(u) for u in MAPS[arm] if u in J)
    ev = sorted(((v['done'], v['res'], u) for u, v in J.items() if v['res'] and v['done']), key=lambda x: x[0])
    runs = sorted(((v['start'], v['end'], v['gpuh']) for v in J.values() if v['gpuh'] > 0), key=lambda x: x[0])

    def gpuh_at(t):
        return sum(g * max(0, min(1, (t - s) / (e - s))) for s, e, g in runs)

    best, curve = 99.0, []
    for t, r, u in ev:
        if r < best:
            best = r
        curve.append({'job': u, 'h': (t - t0) / 3600, 'gpuh': gpuh_at(t), 'res': r, 'best': best})

    def first(thr):
        for c in curve:
            if c['best'] < thr:
                return {'job': c['job'], 'h': round(c['h'], 2), 'gpuh': round(c['gpuh'], 2)}
        return None

    def auc(xkey, xmax):
        xs = [0.0] + [c[xkey] for c in curve] + [xmax]
        ys = [0.0] + [1 / c['best'] for c in curve]
        a = 0.0
        for i in range(len(ys)):
            x0, x1 = min(xs[i], xmax), min(xs[i + 1], xmax)
            a += ys[i] * max(0, x1 - x0)
        return a

    fin_gpuh = gpuh_at(max(J[u]['done'] for u in MAPS[arm] if u in J and J[u]['done']))
    cl_gpuh = gpuh_at(max(J[u]['done'] for u in CONS_LOCAL[arm] if u in J and J[u]['done']))
    o = {
        'n_jobs': len(J), 'n_productive': len(prod), 'n_productive_cons_local_only': len(prod_cl),
        'gpuh_total': sum(v['gpuh'] for v in J.values()),
        'gpuh_productive': sum(J[u]['gpuh'] for u in prod),
        'gpuh_productive_cons_local_only': sum(J[u]['gpuh'] for u in prod_cl),
        'labels_deterministic': dict(collections.Counter(lab.values())),
        'critical_path_jobs': cp_jobs, 'directness_cp_over_total': cp_jobs / len(J),
        'milestones': {k: first(v) for k, v in (('lt4A', 4.0), ('lt3.5A', 3.5), ('lt3A', 3.0),
                                                 ('lt2.8A', 2.8), ('lt2.6A', 2.6), ('lt2.5A', 2.5),
                                                 ('lt2.4A', 2.4), ('lt2.3A', 2.3))},
        'auc_invres_vs_gpuh_to44': auc('gpuh', 44.0),
        'auc_invres_vs_gpuh_to47': auc('gpuh', 47.0),
        'auc_invres_vs_h_to25': auc('h', 25.0),
        'auc_invres_vs_h_to41': auc('h', 41.0),
        'final_map_gpuh': fin_gpuh,
        'cons_local_gpuh': cl_gpuh,
        'curve': curve, 'labels': lab,
    }
    o['productive_frac_jobs'] = o['n_productive'] / o['n_jobs']
    o['productive_frac_gpuh'] = o['gpuh_productive'] / o['gpuh_total']
    out[arm] = o
    print(arm, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items() if k not in ('curve', 'labels')}), flush=True)

    if TIER == 'delivered':
        M = 'job graph from tmp/s8_jobs (scripts/s8_route.py)'
        for mk, mv in [
            ('s8_n_jobs', o['n_jobs']),
            ('s8_n_productive', o['n_productive']),
            ('s8_productive_frac_jobs', o['productive_frac_jobs']),
            ('s8_productive_frac_gpuh', o['productive_frac_gpuh']),
            ('s8_critical_path_jobs', o['critical_path_jobs']),
            ('s8_directness_cp_over_total', o['directness_cp_over_total']),
            ('s8_auc_invres_vs_gpuh_to47', o['auc_invres_vs_gpuh_to47']),
            ('s8_auc_invres_vs_h_to41', o['auc_invres_vs_h_to41']),
            ('s8_final_map_gpuh', o['final_map_gpuh']),
        ]:
            rows.append([arm, '1', 'run', mk, f'{mv:.4f}' if isinstance(mv, float) else str(mv), M, 'out/s8_route.json'])

json.dump(out, open(f'{E}/out/s8_route.json' if TIER == 'delivered' else f'{E}/out/s8_route_produced.json', 'w'), indent=1)
if TIER == 'delivered':
    HEAD = ['arm', 'replicate', 'map_job', 'metric', 'value', 'method', 'source_file']
    with open(f'{E}/out/s8_rows.tsv', 'w', newline='') as f:
        csv.writer(f, delimiter='\t', lineterminator='\n').writerows([HEAD] + rows)
    print(f'wrote {E}/out/s8_route.json and {E}/out/s8_rows.tsv ({len(rows)} rows)')
