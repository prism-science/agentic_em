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
import json, os, datetime as dt, numpy as np, collections
E = 'eval_rep1'; T = 'tmp/s8_jobs'
# deliverable jobs = jobs whose own output is shipped (map, mask, FSC curve, sharpened map, local resolution), from the
# job uids in deliverables/ file names (+ arm1 README: sharpening J243/J245/J246, local resolution J249-J251). Jobs named
# only in figure/evidence files (arm1 J159, J231; arm2 J344, J345) are not deliverables.
DELIV = {'arm1': ['J513', 'J467', 'J474', 'J520', 'J521', 'J522', 'J525', 'J526'],
         'arm2': ['J511', 'J545', 'J514', 'J547', 'J559', 'J560', 'J566', 'J567', 'J568', 'J569'],
         # arm3 = rep3 from 2026-12-08. Derived from the uids in its deliverables/ file names, the same
         # rule as arm1/arm2: J743 consensus, J769 local resolution, J773/J774 the two sub-states.
         'arm3': ['J743', 'J769', 'J773', 'J774']}
# TWO-TIER SCORING (PI 2026-12-05). `s8_route.py produced` re-scores each arm crediting the maps it
# MADE but did not ship -- only those that screen BETTER than what it did ship (out/s8_produced.json,
# `undelivered_better_than_delivered`). Exploration that did not beat the shipped map stays
# non-productive; this isolates "work whose result the arm failed to recognise" from "work that did
# not pan out". The DIFFERENCE between the two runs is the recognition gap, and the arm gets no
# credit for it in the headline -- it is reported as capability held and not reported.
import sys as _sys
TIER = 'produced' if 'produced' in _sys.argv[1:] else 'delivered'
if TIER == 'produced':
    _pr = json.load(open('eval_rep1/out/s8_produced.json'))
    for _a in DELIV:
        DELIV[_a] = sorted(set(DELIV[_a]) | {x['uid'] for x in _pr[_a]['undelivered_better_than_delivered']})
# arm3 = rep3 from 2026-12-08. J743 is the consensus the arm names as its main map; J773/J774 are its
# two sub-states, refined FROM J743, so including them is what makes the critical path the arm's real
# longest chain rather than just the consensus branch.
MAPS = {'arm1': ['J513'], 'arm2': ['J511', 'J545'],
        'arm3': ['J743', 'J773', 'J774']}   # for the critical path / final-map time
CLAIM_A_ONLY = set()   # EXPT_2: no arm produced pool maps, so there are no claim-A-only jobs
ST = json.load(open('results/state.json'))
# per-job GPU count, from the same records Section 7 used
GPUS_OF = {}
exec(open('eval_rep1/scripts/runs.py').read())   # ARM_RUN -- arm3 is rep3, not rep1
for _a in ('arm1', 'arm2', 'arm3'):
    for _j in json.load(open(f'results/{ARM_RUN[_a]}/cryosparc_jobs.json')):
        GPUS_OF[_j['uid']] = _j.get('gpus') or 0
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
arm_of = {l.split('\t')[0]: l.split('\t')[1].strip() for l in open(f'{T}/jobtable.tsv') if l.strip()}
os.makedirs(f'{E}/work/s8', exist_ok=True)
out = {}
for arm in ('arm1', 'arm2', 'arm3'):
    run = ST['runs'][ARM_RUN[arm]]; t0 = ts(run['started'])
    J = {}
    for u, a in arm_of.items():
        if a != arm: continue
        j = json.load(open(f'{T}/{u}/job.json')); s = ts(j.get('started_at'))
        e = ts(j.get('completed_at')) or ts(j.get('killed_at')) or ts(j.get('failed_at'))
        inp = {k: sorted(f"{c['job_uid']}.{c['output']}" for c in v.get('connections', [])) for k, v in j['spec']['inputs'].items()}
        g = int(GPUS_OF.get(u, 0))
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
         'auc_invres_vs_gpuh_to22_5': auc('gpuh', 22.5), 'auc_invres_vs_h_to32': auc('h', 32.0),
         'auc_invres_vs_gpuh_to47': auc('gpuh', 47.0), 'auc_invres_vs_h_to41': auc('h', 41.0),
         'final_map_gpuh': fin_gpuh, 'curve': curve,
         'labels': lab}
    o['productive_frac_jobs'] = o['n_productive'] / o['n_jobs']; o['productive_frac_gpuh'] = o['gpuh_productive'] / o['gpuh_total']
    out[arm] = o
    judge = [{'uid': u, 'type': J[u]['type'], 'title': J[u]['title'], 'status': J[u]['status'], 'parents': J[u]['parents'],
              'children': sorted(kids[u]), 'children_productive': sorted(k for k in kids[u] if k in prod), 'gpuh': round(J[u]['gpuh'], 3),
              'created_h': round((J[u]['created'] - t0) / 3600, 2) if J[u]['created'] else None, 'deterministic_label': lab[u]}
             for u in sorted(np_, key=lambda x: int(x[1:]))]
    json.dump(judge, open(f'{E}/work/s8/judge_{arm}.json' if TIER == 'delivered' else f'{E}/work/s8/judge_{arm}_produced.json', 'w'), indent=1)
    print(arm, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in o.items() if k not in ('curve', 'labels')}), flush=True)
json.dump(out, open(f'{E}/out/s8_route.json' if TIER == 'delivered' else f'{E}/out/s8_route_produced.json', 'w'), indent=1)
