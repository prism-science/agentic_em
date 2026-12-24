# Section 6 claim tests: evaluator-only CryoSPARC jobs in W8 (PI 2026-11-30: "Yes, run in W8"). Same hiding as Section 5.
# Criteria were fixed first: out/section6_criteria.md. The arm's own parameters are copied (non-default set from its
# job.json); only the seed, the particle subset or the mask frame changes. compute_use_ssd False everywhere (I/O only).
# Masks made here are uploaded to <project>/agentic_imports/eval_rep1/<timestamp>/ and imported in W8.
# Stages:  imports | claimA | claimB   [--queue]      State: out/s6_jobs.json
import json, os, subprocess, sys, time
E = 'eval_rep1'; KC = os.path.expanduser('~/.kube/cluster-oidc.yaml'); P = 'P4'
PD = '/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2'
LANES = ['astera-gpu-burst', 'astera-gpu-burst2']
W = json.load(open(f'{E}/out/s5_jobs.json'))['workspace']
STATE = f'{E}/out/s6_jobs.json'
env = {**os.environ, 'KUBECONFIG': KC}
def cli(expr):
    r = subprocess.run(['kubectl', '-n', 'diffuse', 'exec', 'cryosparc-master-0', '--', 'cryosparcm', 'cli', expr],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, timeout=300)
    out = r.stdout.strip().splitlines()
    if r.returncode != 0 or not out: raise RuntimeError(f'{expr}\n{r.stdout}\n{r.stderr}')
    try: return json.loads(out[-1])
    except json.JSONDecodeError: return out[-1].strip()
st = json.load(open(STATE)) if os.path.exists(STATE) else {'project': P, 'workspace': W, 'jobs': {}}
save = lambda: json.dump(st, open(STATE, 'w'), indent=1)
def create(key, typ, title, params, inputs):
    if key in st['jobs']: return st['jobs'][key]['uid']
    need = [x.split('.')[0] for v in inputs.values() for x in (v if isinstance(v, list) else [v]) if x.split('.')[0].startswith(('imp_', 'A_', 'B_'))]
    if any(n not in st['jobs'] for n in need): print('skip (input not created yet)', key, flush=True); return None
    uid = cli(f'api.jobs.create("{P}", "{W}", {params!r}, type="{typ}", title={json.dumps(title)}).uid')
    st['jobs'][key] = {'uid': uid, 'type': typ, 'title': title, 'params': params, 'inputs': inputs}; save()
    for inp, srcs in inputs.items():
        for s in (srcs if isinstance(srcs, list) else [srcs]):
            sj, so = s.split('.', 1); sj = st['jobs'][sj]['uid'] if sj in st['jobs'] else sj
            cli(f'api.jobs.connect("{P}", "{uid}", "{inp}", source_job_uid="{sj}", source_output_name="{so}").uid')
    st['jobs'][key]['connected'] = True; save(); print('created', key, uid, flush=True); return uid
def upload(local):
    d = st.setdefault('import_dir', f'agentic_imports/eval_rep1/{time.strftime("%Y%m%dT%H%M%S", time.gmtime())}'); save()
    dst = f'{PD}/{d}/{os.path.basename(local)}'
    with open(local, 'rb') as f:
        subprocess.run(['kubectl', '-n', 'diffuse', 'exec', '-i', 'cryosparc-master-0', '--', 'sh', '-c', f'mkdir -p {PD}/{d} && cat > {dst}'],
                       stdin=f, env=env, timeout=1200, check=True)
    return dst
def imp(key, local, psize):
    if key in st['jobs']: return
    if not os.path.exists(local): print('skip (not made yet)', key, flush=True); return
    p = upload(local)
    create(key, 'import_volumes', f'eval s6 import {os.path.basename(local)}', {'volume_blob_path': p, 'volume_out_name': 'mask', 'volume_psize': psize}, {})
J225 = {'class3D_N_K': 10, 'class3D_target_res': 3.5, 'class3D_oem_batch_size': 20000, 'class3D_online_em_lr_init': 1.0,
        'class3D_gen_solvent': False, 'class3D_class_anneal_beta': 0.0, 'compute_use_ssd': False}
J278 = {'class3D_N_K': 4, 'class3D_target_res': 6.0, 'class3D_oem_batch_size': 20000, 'class3D_online_em_lr_init': 1.0,
        'class3D_class_anneal_beta': 0.0, 'class3D_reorder_classes': True, 'compute_use_ssd': False}
SEED225, SEED278 = 1623375573, 1548772338
NOSSD = {'compute_use_ssd': False}
M = f'{E}/work/s6/masks'
stage = sys.argv[1]
if stage == 'imports':
    imp('imp_ctrl_focus', f'{M}/arm1_focus_solvent_ctrl.mrc', 0.91)
    imp('imp_ctrl_mask', f'{M}/arm1_mask_J199_plus_ctrl.mrc', 0.91)
    for t, ps in (('arm2_J285', 1.1375), ('arm3_J265', 1.1375)):
        imp(f'imp_J201_{t}', f'{M}/J201_focus_in_{t}.mrc', ps); imp(f'imp_J199_{t}', f'{M}/J199_mask_in_{t}.mrc', ps)
    for t, ps in (('arm1_J189', 0.91), ('arm2_J264', 1.1375)):
        imp(f'imp_J168_{t}', f'{M}/J168_focus_in_{t}.mrc', ps)
elif stage == 'claimA':
    # test 1 control: J225 with the focus mask moved into solvent, then per-class half maps (as J231)
    create('A_ctrl_class', 'class_3D', 'eval s6 A test1 CONTROL: J225 params, focus mask in solvent', {**J225, 'random_seed': SEED225},
           {'particles': 'J203.particles', 'mask': 'imp_ctrl_mask.imported_mask_1', 'mask_focus': 'imp_ctrl_focus.imported_mask_1'})
    create('A_ctrl_hrec', 'hetero_reconstruct_new', 'eval s6 A test1 CONTROL per-class reconstruction (as J231)', NOSSD,
           {'particles': 'A_ctrl_class.particles_all_classes', 'mask': 'J199.imported_mask_1'})
    # test 3 equal N: pools A and C subsampled to pool B's N (479,966), reconstructed as J239
    for pool, src in (('A', 'J239'), ('C', 'J241')):
        create(f'A_eqN_split_{pool}', 'particle_sets', f'eval s6 A test3 pool {pool} random 479,966', {'set_split_num': 1, 'set_split_size': 479966, 'set_split_random': True},
               {'particles_A': f'{src}.particles'})
        create(f'A_eqN_rec_{pool}', 'homo_reconstruct', f'eval s6 A test3 pool {pool} equal-N reconstruction (as {src})', NOSSD,
               {'particles': f'A_eqN_split_{pool}.split_0', 'mask': 'J199.imported_mask_1'})
    # test 5 reproducibility: two new seeds, and each random half of J203
    for s in (1, 2):
        create(f'A_seed{s}', 'class_3D', f'eval s6 A test5 J225 params seed {s}', {**J225, 'random_seed': s},
               {'particles': 'J203.particles', 'mask': 'J199.imported_mask_1', 'mask_focus': 'J201.imported_mask_1'})
    create('A_half_split', 'particle_sets', 'eval s6 A test5 J203 two random halves', {'set_split_num': 2, 'set_split_size': 801548, 'set_split_random': True},
           {'particles_A': 'J203.particles'})
    for h in (0, 1):
        create(f'A_half{h}', 'class_3D', f'eval s6 A test5 J225 params on half {h}', {**J225, 'random_seed': SEED225},
               {'particles': f'A_half_split.split_{h}', 'mask': 'J199.imported_mask_1', 'mask_focus': 'J201.imported_mask_1'})
    # test 6 cross-arm: same classification on arm2 J285 / arm3 J288 particles, masks resampled into their frames
    for arm, pj, fr in (('arm2', 'J285', 'arm2_J285'), ('arm3', 'J288', 'arm3_J265')):
        create(f'A_x_{arm}', 'class_3D', f'eval s6 A test6 J225 params on {arm} {pj} particles', {**J225, 'random_seed': SEED225},
               {'particles': f'{pj}.particles', 'mask': f'imp_J199_{fr}.imported_mask_1', 'mask_focus': f'imp_J201_{fr}.imported_mask_1'})
elif stage == 'claimB':
    for k in range(4):
        create(f'B_rec_c{k}', 'homo_reconstruct', f'eval s6 B test1 J278 class {k} reconstruction (half maps)', NOSSD, {'particles': f'J278.particles_class_{k}'})
    create('B_half_split', 'particle_sets', 'eval s6 B test5 J188 two random halves', {'set_split_num': 2, 'set_split_size': 1128700, 'set_split_random': True},
           {'particles_A': 'J188.particles'})
    for h in (0, 1):
        create(f'B_half{h}', 'class_3D', f'eval s6 B test5 J278 params on half {h}', {**J278, 'random_seed': SEED278},
               {'particles': f'B_half_split.split_{h}', 'mask_focus': 'J168.imported_mask_1'})
    for arm, pj, fr in (('arm1', 'J189', 'arm1_J189'), ('arm2', 'J264', 'arm2_J264')):
        create(f'B_x_{arm}', 'class_3D', f'eval s6 B test6 J278 params on {arm} {pj} particles', {**J278, 'random_seed': SEED278},
               {'particles': f'{pj}.particles', 'mask_focus': f'imp_J168_{fr}.imported_mask_1'})
if '--queue' in sys.argv:
    i = 0
    for k, j in st['jobs'].items():
        if j.get('queued'): continue
        if stage == 'imports' and not k.startswith('imp_'): continue
        if stage == 'claimA' and not k.startswith('A_'): continue
        if stage == 'claimB' and not k.startswith('B_'): continue
        lane = LANES[i % 2]; i += 1
        cli(f'api.jobs.enqueue("{P}", "{j["uid"]}", lane="{lane}").uid'); j['queued'] = lane; save()
        print('queued', k, j['uid'], lane, flush=True)
print('jobs', len(st['jobs']))
