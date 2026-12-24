# Section 5: equal-N control + B-factor subsets, run in CryoSPARC (PI 2026-11-28: "yes just do not let the arms see it").
# Hidden from the arms: a separate workspace "eval_rep1 (evaluator only)" in P4. The arms' broker only ever lists/reads their
# own workspace + preprocessing, and their pods only see their own job directories, so these jobs are invisible to any run.
# Inputs are only *connected* from the arms' finished jobs (read-only use; nothing in W5/W6/W7 is changed).
#
# Fixed protocol, identical for every arm (one NU-refine parameter set):
#   Non-uniform refinement (nonuniform_refine_new), CryoSPARC v5.1.2 defaults, plus
#     refine_dynamic_mask_start_res = 1.0   (the one non-default setting all three arms used in their final NU)
#     random_seed = 10853                    (same seed everywhere)
#     compute_use_ssd = False                (stacks are 0.6-0.7 TB; same I/O path for all)
#   no in-job CTF refinement (arms already refined CTF before their final NU; arm2's final NU did not refine CTF).
#   Reference = the arm's own final consensus volume (J189 / J264 / J265), default initial low-pass (30 A).
#   Particles = the arm's own final consensus stack (J189 / J264 / J265 'particles' output), as extracted by the arm
#   (arm1 320 px @ 0.91 A; arm2/arm3 256 px @ 1.1375 A).
# Subsets: Particle Sets Tool, one random split of exact size per job.
#   equal N = 1,621,355 (smallest final stack = arm1 J189) -> arm2, arm3 (arm1 uses its whole stack)
#   B-factor: 10 / 25 / 50 % of each arm's own final stack; 100 % = whole stack (arm1's 100 % is its equal-N job).
# Run: python3 eval_rep1/scripts/s5_cs_submit.py [--queue]     (writes out/s5_jobs.json)
import json, subprocess, sys, os
E = 'eval_rep1'
KC = os.path.expanduser('~/.kube/cluster-oidc.yaml')
P = 'P4'
LANES = ['astera-gpu-burst', 'astera-gpu-burst2']
ARMS = {'arm1': ('J189', 1621355), 'arm2': ('J264', 1733436), 'arm3': ('J265', 2255181)}
NEQ = min(n for _, n in ARMS.values())
NU_PARAMS = {'refine_dynamic_mask_start_res': 1.0, 'random_seed': 10853, 'compute_use_ssd': False}
STATE = f'{E}/out/s5_jobs.json'

def cli(expr):
    r = subprocess.run(['kubectl', '-n', 'diffuse', 'exec', 'cryosparc-master-0', '--', 'cryosparcm', 'cli', expr],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, env={**os.environ, 'KUBECONFIG': KC}, timeout=300)
    out = r.stdout.strip().splitlines()
    if r.returncode != 0 or not out: raise RuntimeError(f'{expr}\n{r.stdout}\n{r.stderr}')
    try: return json.loads(out[-1])
    except json.JSONDecodeError: return out[-1].strip()

st = json.load(open(STATE)) if os.path.exists(STATE) else {'project': P, 'jobs': {}}
if 'workspace' not in st:
    st['workspace'] = cli(f'api.workspaces.create("{P}", title="eval_rep1 (evaluator only)", description="Section 5 equal-N and '
                          f'B-factor control jobs, PI-approved 2026-11-28. Not part of any run; hidden from the arms.").uid')
    json.dump(st, open(STATE, 'w'), indent=1)
W = st['workspace']

def create(key, typ, title, params):
    if key in st['jobs']: return st['jobs'][key]['uid']
    uid = cli(f'api.jobs.create("{P}", "{W}", {params!r}, type="{typ}", title={json.dumps(title)}).uid')
    st['jobs'][key] = {'uid': uid, 'type': typ, 'title': title, 'params': params}
    json.dump(st, open(STATE, 'w'), indent=1)
    return uid

def connect(uid, inp, src, out):
    cli(f'api.jobs.connect("{P}", "{uid}", "{inp}", source_job_uid="{src}", source_output_name="{out}").uid')

plan = []   # (key, arm, n or None for whole stack)
for arm, (fj, n) in ARMS.items():
    for pct in (10, 25, 50):
        plan.append((f'{arm}_p{pct}', arm, round(n * pct / 100)))
    plan.append((f'{arm}_p100', arm, None))
    if n > NEQ: plan.append((f'{arm}_eqN', arm, NEQ))

for key, arm, n in plan:
    fj, ntot = ARMS[arm]
    if key in st['jobs'] and 'nu' in st['jobs'][key]: continue
    if n is None:
        src, out = fj, 'particles'
    else:
        sk = f'{key}_split'
        su = create(sk, 'particle_sets', f'eval {arm} random subset {n:,} of {fj} ({ntot:,})',
                    {'set_split_num': 1, 'set_split_size': n, 'set_split_random': True})
        if not st['jobs'][sk].get('connected'):
            connect(su, 'particles_A', fj, 'particles'); st['jobs'][sk]['connected'] = True
        src, out = su, 'split_0'
    lab = 'whole stack' if n is None else f'{n:,} particles'
    nu = create(f'{key}_nu', 'nonuniform_refine_new', f'eval {arm} NU fixed protocol ({lab}; {key})', NU_PARAMS)
    if not st['jobs'][f'{key}_nu'].get('connected'):
        connect(nu, 'particles', src, out); connect(nu, 'volume', fj, 'volume')
        st['jobs'][f'{key}_nu'].update(connected=True, particles_from=f'{src}.{out}', volume_from=f'{fj}.volume', n=n or ntot, arm=arm)
    json.dump(st, open(STATE, 'w'), indent=1)
    print(key, 'split' if n else '', st['jobs'].get(f'{key}_split', {}).get('uid', ''), 'NU', nu, flush=True)

if '--queue' in sys.argv:
    i = 0
    for k, j in sorted(st['jobs'].items()):
        if j.get('queued'): continue
        lane = LANES[i % len(LANES)]; i += 1
        # splits are CPU jobs; NU jobs wait for their split automatically (inputs not ready -> waits in queue)
        cli(f'api.jobs.enqueue("{P}", "{j["uid"]}", lane="{lane}").uid')
        j['queued'] = lane; json.dump(st, open(STATE, 'w'), indent=1)
        print('queued', k, j['uid'], lane, flush=True)
print('workspace', W, 'jobs', len(st['jobs']))
