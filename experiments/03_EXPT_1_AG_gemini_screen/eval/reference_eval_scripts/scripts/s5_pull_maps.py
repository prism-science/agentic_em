# Section 5: copy the final half maps (+ CryoSPARC FSC mask) of every COMPLETED evaluation NU job (out/s5_jobs.json) from
# PRISM, read-only, sha256-verified, in 64 MB chunks (as for J288). -> maps/s5/<key>/  ; skips jobs already copied.
import hashlib, json, os, re, subprocess
E = 'eval_rep1'; KC = os.path.expanduser('~/.kube/cluster-oidc.yaml'); CH = 64 << 20
PD = '/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2'
env = {**os.environ, 'KUBECONFIG': KC}
def ex(cmd, dest=None):
    a = ['kubectl', '-n', 'diffuse', 'exec', 'cryosparc-master-0', '--', 'sh', '-c', cmd]
    if dest:
        with open(dest, 'ab') as f: subprocess.run(a, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.DEVNULL, env=env, timeout=600, check=True)
    else: return subprocess.run(a, stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=600, check=True).stdout.decode()
st = json.load(open(f'{E}/out/s5_jobs.json'))
nus = {k[:-3]: j['uid'] for k, j in st['jobs'].items() if k.endswith('_nu')}
stat = dict(re.findall(r"\('(J\d+)', '(\w+)'\)", ex("cryosparcm cli 'str(sorted([(j.uid, str(j.status.value)) for j in api.jobs.find(project_uid=\"P4\", workspace_uid=\"" + st['workspace'] + "\")]))'")))
for key, uid in sorted(nus.items()):
    out = f'{E}/maps/s5/{key}'
    if stat.get(uid) != 'completed' or os.path.exists(f'{out}/DONE'): continue
    files = ex(f'ls {PD}/{uid}').split()
    it = max(int(m.group(1)) for f in files if (m := re.match(rf'{uid}_(\d+)_volume_map_half_A\.mrc$', f)))
    os.makedirs(out, exist_ok=True)
    for suf in ('volume_map_half_A', 'volume_map_half_B', 'volume_mask_fsc'):
        n = f'{uid}_{it:03d}_{suf}.mrc'; sha, size = ex(f"sha256sum {PD}/{uid}/{n} | cut -d' ' -f1; stat -c %s {PD}/{uid}/{n}").split()
        size = int(size); dst = f'{out}/{n}'
        for attempt in range(3):
            open(dst, 'wb').close()
            for off in range(0, size, CH):
                ex(f'dd if={PD}/{uid}/{n} iflag=skip_bytes,count_bytes skip={off} count={min(CH, size - off)} bs=4M 2>/dev/null', dst)
            if hashlib.sha256(open(dst, 'rb').read()).hexdigest() == sha: break
        else: raise RuntimeError(f'sha mismatch {dst}')
    json.dump({'uid': uid, 'iteration': it}, open(f'{out}/info.json', 'w'))
    open(f'{out}/DONE', 'w').close(); print('OK', key, uid, it, flush=True)
