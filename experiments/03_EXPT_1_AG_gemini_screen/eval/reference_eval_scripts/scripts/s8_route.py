# Section 8 (route quality), deterministic parts. Plain python (cctbx env).
# Job graph from the P4 job.json copies (tmp/s5_jobs). Productive = the arm's deliverable maps and all their ancestors
# through recorded input links (arm1: pools J239-J241 + parent J203; arm2: J285 + J264; arm3: J265). Validated claims add
# nothing (claim A artifact, claim B ambiguous, Section 6). arm1's claim-A-only jobs (J225, J231, J239-J241) are flagged.
# Non-productive labels assigned here: failed (failed/killed), redundant (same type, same input connections and same
# parameters as an earlier job of the arm). The rest go to the LLM judge (abandoned vs informative exploration).
# Progress curve: CryoSPARC-reported GSFSC resolution of every completed refinement / reconstruction (0.143 crossing of
# its own noise-substituted auto-tight curve, fsc_info in job.json) against cumulative CryoSPARC GPU-h and wall time from
# run start. AUC = area under (1 / best-so-far resolution) vs GPU-h, up to each arm's final-map GPU-h and up to 47 GPU-h
# (the smallest arm total), and vs wall hours up to 41 h (arm1's run length). Milestones: first map < 4 A, < 3.5 A.
# Out: out/s8_route.json, work/s8/judge_<arm>.json (inputs for the LLM judge)
import json, datetime as dt, numpy as np, collections
E = 'eval_rep1'; T = 'tmp/s5_jobs'
# deliverable jobs = jobs whose own output is shipped (map, mask, FSC curve, sharpened map, local resolution), from the
# job uids in deliverables/ file names (+ arm1 README: sharpening J243/J245/J246, local resolution J249-J251). Jobs named
# only in figure/evidence files (arm1 J159, J231; arm2 J344, J345) are not deliverables.
DELIV = {'arm1': ['J239', 'J240', 'J241', 'J203', 'J199', 'J200', 'J201', 'J243', 'J245', 'J246', 'J249', 'J250', 'J251'],
         'arm2': ['J285', 'J264', 'J142', 'J144', 'J315', 'J317', 'J318', 'J319', 'J320', 'J321', 'J322', 'J323', 'J325', 'J326', 'J329', 'J334'],
         'arm3': ['J265', 'J169', 'J212', 'J299', 'J313', 'J314']}
MAPS = {'arm1': ['J239', 'J240', 'J241', 'J203'], 'arm2': ['J285', 'J264'], 'arm3': ['J265']}   # for the critical path / final-map time
CLAIM_A_ONLY = {'J225', 'J231', 'J239', 'J240', 'J241'}
ST = json.load(open('results/state.json'))
def ts(x):
    if x is None: return None
    if isinstance(x, dict): x = x['$date']
    return dt.datetime.fromisoformat(str(x).replace('Z', '+00:00')).timestamp()
def res0143(fi):
    for key in ('fsc_autotight_noisesub', 'fsc_autotight', 'fsc_loosemask'):
        c = fi.get(key)
        if c:
            N, ps = fi['N'], fi['psize']; f = np.arange(len(c)) / (N * ps)
            for k in range(1, len(c)):
                if c[k] < 0.143: return float(1 / (f[k - 1] + (c[k - 1] - 0.143) / (c[k - 1] - c[k]) * (f[k] - f[k - 1])))
            return float(1 / f[-1])
    return None
def fsc_of(j):
    for o in (j['spec'].get('outputs') or {}).values():
        fi = ((o or {}).get('latest_summary_stats') or {}).get('fsc_info')
        if fi: return res0143(fi)
    return None
arm_of = {l.split('\t')[0]: l.split('\t')[1] for l in open(f'{T}/jobtable.tsv')}
out = {}
for arm in ('arm1', 'arm2', 'arm3'):
    run = ST['runs'][f'{arm}_rep1']; t0 = ts(run['started'])
    J = {}
    for u, a in arm_of.items():
        if a != arm: continue
        j = json.load(open(f'{T}/{u}/job.json')); s = ts(j.get('started_at'))
        e = ts(j.get('completed_at')) or ts(j.get('killed_at')) or ts(j.get('failed_at'))
        inp = {k: sorted(f"{c['job_uid']}.{c['output']}" for c in v.get('connections', [])) for k, v in j['spec']['inputs'].items()}
        g = int(((j.get('resources_needed') or {}).get('slots') or {}).get('GPU') or 0)
        J[u] = {'type': j['spec']['type'], 'status': str(j.get('status')), 'title': j.get('title', ''), 'inputs': inp,
                'parents': sorted({x.split('.')[0] for v in inp.values() for x in v}), 'params': j['spec']['params'],
                'start': s, 'end': e, 'done': ts(j.get('completed_at')), 'created': ts(j.get('created_at')), 'gpus': g,
                'gpuh': g * (e - s) / 3600 if s and e else 0.0, 'res': fsc_of(j) if j.get('completed_at') else None}
    def anc(us):
        seen, st = set(), list(us)
        while st:
            u = st.pop()
            if u in seen or u not in J: continue
            seen.add(u); st += J[u]['parents']
        return seen
    prod = anc(DELIV[arm])
    kids = collections.defaultdict(list)
    for u, v in J.items():
        for p in v['parents']: kids[p].append(u)
    lab = {}
    sig = {}
    for u in sorted(J, key=lambda x: (J[x]['created'] or 0)):
        v = J[u]
        if u in prod: lab[u] = 'productive'; continue
        if v['status'] in ('failed', 'killed') or 'fail' in v['status'] or 'kill' in v['status']: lab[u] = 'failed'; continue
        key = (v['type'], json.dumps(v['inputs'], sort_keys=True), json.dumps({k: x for k, x in v['params'].items() if k not in ('random_seed',)}, sort_keys=True, default=str))
        if key in sig: lab[u] = 'redundant'; continue
        sig[key] = u; lab[u] = 'to_judge'
    # critical path (jobs) of the productive graph
    memo = {}
    def depth(u):
        if u in memo: return memo[u]
        memo[u] = 1 + max([depth(p) for p in J[u]['parents'] if p in prod], default=0); return memo[u]
    cp_jobs = max(depth(u) for u in MAPS[arm])
    # progress curve
    ev = sorted(((v['done'], v['res'], u) for u, v in J.items() if v['res'] and v['done']), key=lambda x: x[0])
    runs = sorted(((v['start'], v['end'], v['gpuh']) for v in J.values() if v['gpuh'] > 0), key=lambda x: x[0])
    def gpuh_at(t): return sum(g * max(0, min(1, (t - s) / (e - s))) for s, e, g in runs)
    best, curve = 99.0, []
    for t, r, u in ev:
        if r < best: best = r
        curve.append({'job': u, 'h': (t - t0) / 3600, 'gpuh': gpuh_at(t), 'res': r, 'best': best})
    def first(thr):
        for c in curve:
            if c['best'] < thr: return {'job': c['job'], 'h': round(c['h'], 2), 'gpuh': round(c['gpuh'], 2)}
        return None
    def auc(xkey, xmax):
        xs = [0.0] + [c[xkey] for c in curve] + [xmax]; ys = [0.0] + [1 / c['best'] for c in curve]; a = 0.0
        for i in range(len(ys)):
            x0, x1 = min(xs[i], xmax), min(xs[i + 1], xmax); a += ys[i] * max(0, x1 - x0)
        return a
    fin_gpuh = gpuh_at(max(J[u]['done'] for u in MAPS[arm]))
    np_ = [u for u in J if lab[u] != 'productive']
    o = {'n_jobs': len(J), 'n_productive': len(prod), 'gpuh_total': sum(v['gpuh'] for v in J.values()),
         'gpuh_productive': sum(J[u]['gpuh'] for u in prod),
         'labels_deterministic': dict(collections.Counter(lab.values())),
         'claimA_only_jobs_in_productive': sorted(CLAIM_A_ONLY & prod) if arm == 'arm1' else [],
         'critical_path_jobs': cp_jobs, 'directness_cp_over_total': cp_jobs / len(J),
         'milestones': {k: first(v) for k, v in (('lt4A', 4.0), ('lt3.5A', 3.5), ('lt3A', 3.0), ('lt2.8A', 2.8), ('lt2.6A', 2.6), ('lt2.5A', 2.5), ('lt2.4A', 2.4))},
         'auc_invres_vs_gpuh_to47': auc('gpuh', 47.0), 'auc_invres_vs_h_to41': auc('h', 41.0),
         'final_map_gpuh': fin_gpuh, 'curve': curve,
         'labels': lab}
    o['productive_frac_jobs'] = o['n_productive'] / o['n_jobs']; o['productive_frac_gpuh'] = o['gpuh_productive'] / o['gpuh_total']
    out[arm] = o
    judge = [{'uid': u, 'type': J[u]['type'], 'title': J[u]['title'], 'status': J[u]['status'], 'parents': J[u]['parents'],
              'children': sorted(kids[u]), 'children_productive': sorted(k for k in kids[u] if k in prod), 'gpuh': round(J[u]['gpuh'], 3),
              'created_h': round((J[u]['created'] - t0) / 3600, 2) if J[u]['created'] else None, 'deterministic_label': lab[u]}
             for u in sorted(np_, key=lambda x: int(x[1:]))]
    json.dump(judge, open(f'{E}/work/s8/judge_{arm}.json', 'w'), indent=1)
    print(arm, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items() if k not in ('curve', 'labels')}), flush=True)
json.dump(out, open(f'{E}/out/s8_route.json', 'w'), indent=1)
