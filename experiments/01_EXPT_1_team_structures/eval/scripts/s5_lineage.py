# Section 5 funnel: trace the particle lineage of each arm's final job through CryoSPARC job.json files
# (copied read-only from P4 to harness/tmp/s5_jobs). Prints a tree: job, type, particle inputs, output counts.
import json, sys
D = sys.argv[1]
J = {}
def job(u):
    if u not in J: J[u] = json.load(open(f'{D}/{u}/job.json'))
    return J[u]
def pin(d):   # particle input connections
    out = []
    for g in d.get('input_slot_groups', []):
        if g.get('type') != 'particle': continue
        for c in g.get('connections', []): out.append((g['name'], c['job_uid'], c['group_name']))
    return out
def cnt(d, grp):
    for o in d.get('output_result_groups', []):
        if o['name'] == grp: return o.get('num_items')
seen = set()
def walk(u, grp, depth):
    d = job(u)
    print('  ' * depth + f"{u} {d['job_type']} [{grp}={cnt(d, grp)}] {(d.get('title') or '')[:40]}")
    if u in seen: print('  ' * depth + '  (see above)'); return
    seen.add(u)
    for slot, pu, pg in pin(d): walk(pu, pg, depth + 1)
for u in sys.argv[2:]:
    seen.clear(); print('=====', u); walk(u, 'particles', 0)
