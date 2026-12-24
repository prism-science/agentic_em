# Section 7: compute efficiency and idle GPUs, rep1. Plain python (cctbx env).
# Sources: P4 job.json copies (tmp/s5_jobs; times queued/started/completed/killed/failed, GPU slots, input links),
# launcher state (results/state.json: run start/end, account pauses), stream.jsonl timestamps (agent activity).
# The launcher's 60 s GPU sampler recorded 0 for every sample in all three runs (known sampler bug), so per-GPU
# utilisation is not available; occupancy is reconstructed from CryoSPARC job run windows (GPU slots x time).
# Standalone GPU tools outside CryoSPARC were not used by any arm (job table + notebooks), so this is complete for GPUs.
# Each arm had its own worker pod with 2 H200 (state.json gpu_uuids), not 4 as in the plan; both are reported.
#
# Idle classification, per idle GPU-minute inside the run window (first matching rule wins):
#   waiting   : launcher account pause (shared usage window) -> "agent waiting" (not a human; no human messages were sent)
#   latency   : no CryoSPARC job running at all (GPU or CPU) -> agent latency (thinking / polling / writing)
#   under     : a running multi-GPU-capable job (extract, 2D classification, RBMC) uses fewer GPUs than the pod has
#   parallel  : another job of the arm, started later, had all its input jobs completed (= runnable) at that minute
#   unavoid   : otherwise (dependency chain or a CPU-only step running)
# Avoidable idle = parallel + under + latency (waiting is excluded: account limits are outside the agent's control).
# Makespan: list scheduling (critical-path priority) of the same job graph (all jobs that ran, observed durations, GPU
# slots; CPU jobs unlimited; preprocessing inputs ready at t0; zero agent latency) on 2 and on 4 GPUs.
# Out: out/s7_compute.json, work/s7/timeline_<arm>.npz
import json, datetime as dt, numpy as np, collections
E = 'eval_rep1'; T = 'tmp/s5_jobs'
MULTI = {'extract_micrographs_multi', 'class_2D_new', 'reference_motion_correction'}
FINAL = {'arm1': ['J239', 'J240', 'J241'], 'arm2': ['J285', 'J264'], 'arm3': ['J265']}
ST = json.load(open('results/state.json'))
def ts(x):
    if x is None: return None
    if isinstance(x, dict): x = x['$date']
    return dt.datetime.fromisoformat(str(x).replace('Z', '+00:00')).timestamp()
arm_of = {l.split('\t')[0]: l.split('\t')[1] for l in open(f'{T}/jobtable.tsv')}
out = {}
for arm in ('arm1', 'arm2', 'arm3'):
    run = ST['runs'][f'{arm}_rep1']; t0, t1 = ts(run['started']), ts(run['ended']); NG = len(run['gpu_uuids'])
    pauses = [(ts(p['start']), ts(p.get('end') or p['until'])) for p in run.get('pauses', [])]
    J = {}
    for u, a in arm_of.items():
        if a != arm: continue
        j = json.load(open(f'{T}/{u}/job.json')); s = ts(j.get('started_at'))
        e = ts(j.get('completed_at')) or ts(j.get('killed_at')) or ts(j.get('failed_at'))
        par = sorted({c['job_uid'] for v in j['spec']['inputs'].values() for c in v.get('connections', [])})
        J[u] = {'type': j['spec']['type'], 'status': str(j.get('status')), 'created': ts(j.get('created_at')), 'start': s, 'end': e,
                'gpus': int(((j.get('resources_needed') or {}).get('slots') or {}).get('GPU') or 0),
                'parents': par, 'done': ts(j.get('completed_at'))}
    ran = {u: v for u, v in J.items() if v['start'] and v['end'] and v['end'] > v['start']}
    # minute grid
    tm = np.arange(t0, t1, 60.0); n = len(tm)
    busy = np.zeros(n); cpu = np.zeros(n, bool); under = np.zeros(n); paused = np.zeros(n, bool); runnable = np.zeros(n, bool)
    for a, b in pauses: paused |= (tm >= a) & (tm < b)
    for u, v in ran.items():
        m = (tm >= v['start']) & (tm < v['end'])
        if v['gpus'] > 0:
            busy[m] += v['gpus']
            if v['type'] in MULTI and v['gpus'] < NG: under[m] = np.maximum(under[m], NG - v['gpus'])
        else: cpu |= m
    for u, v in ran.items():                                         # runnable but not yet started
        if v['gpus'] == 0: continue
        dep = [J[p]['done'] for p in v['parents'] if p in J]
        if any(d is None for d in dep): continue
        r0 = max(dep) if dep else t0
        runnable |= (tm >= r0) & (tm < v['start'])
    busy = np.minimum(busy, NG); idle = NG - busy
    anyjob = (busy > 0) | cpu
    cat = {k: np.zeros(n) for k in ('waiting', 'latency', 'under', 'parallel', 'unavoid')}
    cat['waiting'][paused] = idle[paused]
    lat = ~paused & ~anyjob; cat['latency'][lat] = idle[lat]
    rest = ~paused & anyjob
    u_ = np.minimum(under, idle) * rest; cat['under'] = u_
    left = idle * rest - u_
    cat['parallel'][rest & runnable] = left[rest & runnable]; cat['unavoid'][rest & ~runnable] = left[rest & ~runnable]
    h = lambda x: float(x.sum() / 60)
    used = float(sum(v['gpus'] * (v['end'] - v['start']) for v in ran.values()) / 3600)
    wall_h = (t1 - t0) / 3600; pause_h = h(paused.astype(float))
    # list scheduling
    def schedule(jobs, ng):
        rem = {}
        def cp(u):
            if u in rem: return rem[u]
            kids = [k for k, v in jobs.items() if u in v['parents']]
            rem[u] = (jobs[u]['end'] - jobs[u]['start']) + max([cp(k) for k in kids], default=0); return rem[u]
        for u in jobs: cp(u)
        fin, t, free, running, done = {}, 0.0, ng, [], set()
        pending = set(jobs)
        while pending or running:
            ready = [u for u in pending if all((p not in jobs) or (p in done) for p in jobs[u]['parents'])]
            ready.sort(key=lambda u: -rem[u])
            for u in ready:
                g = min(jobs[u]['gpus'], ng)
                if g <= free:
                    free -= g; d = jobs[u]['end'] - jobs[u]['start']; running.append((t + d, u, g)); pending.discard(u)
            if not running: break
            running.sort(); te, u, g = running.pop(0); t = te; free += g; done.add(u); fin[u] = te
            while running and running[0][0] <= t: te, u2, g2 = running.pop(0); free += g2; done.add(u2); fin[u2] = te
        return max(fin.values()) / 3600
    def ancestors(us):
        seen, st = set(), list(us)
        while st:
            u = st.pop()
            if u in seen or u not in J: continue
            seen.add(u); st += J[u]['parents']
        return seen
    prod = {u: v for u, v in ran.items() if u in ancestors(FINAL[arm])}
    first = min(v['start'] for v in ran.values()); fin_t = max(J[u]['done'] for u in FINAL[arm])
    o = {'n_gpus_pod': NG, 'run_wall_h': wall_h, 'account_paused_h': pause_h, 'run_active_h': wall_h - pause_h,
         'gpuh_available_wall': NG * wall_h, 'gpuh_available_active': NG * (wall_h - pause_h), 'gpuh_used_cryosparc': used,
         'utilisation_wall': used / (NG * wall_h), 'utilisation_active': used / (NG * (wall_h - pause_h)),
         'idle_gpuh': {k: h(v) for k, v in cat.items()}, 'n_jobs_ran': len(ran), 'n_jobs_productive_ran': len(prod),
         'actual_first_job_to_final_map_h': (fin_t - first) / 3600,
         'actual_run_start_to_final_map_h': (fin_t - t0) / 3600,
         'ideal_makespan_all_jobs_h': {'2gpu': schedule(ran, 2), '4gpu': schedule(ran, 4)},
         'ideal_makespan_productive_h': {'2gpu': schedule(prod, 2), '4gpu': schedule(prod, 4)},
         'critical_path_productive_h': schedule(prod, 99)}
    o['idle_gpuh_total'] = sum(o['idle_gpuh'].values())
    o['avoidable_idle_gpuh'] = o['idle_gpuh']['parallel'] + o['idle_gpuh']['under'] + o['idle_gpuh']['latency']
    o['avoidable_idle_pct_of_used'] = 100 * o['avoidable_idle_gpuh'] / used
    pb = sum(max(0, min(b, fin_t) - max(a, first)) for a, b in pauses) / 3600
    o['actual_first_job_to_final_map_active_h'] = o['actual_first_job_to_final_map_h'] - pb
    for g in ('2gpu', '4gpu'):
        o[f'makespan_efficiency_all_{g}'] = o['ideal_makespan_all_jobs_h'][g] / o['actual_first_job_to_final_map_active_h']
        o[f'makespan_efficiency_productive_{g}'] = o['ideal_makespan_productive_h'][g] / o['actual_first_job_to_final_map_active_h']
    # agent latency gaps: GPU job end -> next GPU job start (outside pauses)
    gs = sorted((v['start'], v['end']) for v in ran.values() if v['gpus'] > 0); gaps = []
    for (s1, e1), (s2, e2) in zip(gs, gs[1:]):
        if s2 > e1 and not any(a < s2 and b > e1 for a, b in pauses): gaps.append((s2 - e1) / 60)
    o['gpu_job_gaps_min'] = {'n': len(gaps), 'median': float(np.median(gaps)) if gaps else None, 'p90': float(np.percentile(gaps, 90)) if gaps else None,
                             'sum_h': float(sum(gaps) / 60)}
    out[arm] = o
    np.savez_compressed(f'{E}/work/s7/timeline_{arm}.npz', t=tm, busy=busy, paused=paused, **{f'idle_{k}': v for k, v in cat.items()})
    print(arm, json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in o.items() if not isinstance(v, dict)}),
          {k: round(v, 1) for k, v in o['idle_gpuh'].items()}, o['ideal_makespan_productive_h'], flush=True)
json.dump(out, open(f'{E}/out/s7_compute.json', 'w'), indent=1)
