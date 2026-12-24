# EXPT_2 Section 6: BYTE-IDENTICAL port of EXPT_1 harness/eval_rep1/scripts/s6_fetch_class.py.
# It takes the job ids on the command line and reads the same P4 project directory, so there is
# nothing experiment-specific in it. EXPT_2 calls it for the three claim jobs (J472/J552/J550) and
# later for the test5/test6 reruns.
# Section 6: fetch a finished class_3D job's final class volumes (maps/s6/<job>/) and per-particle class posteriors
# (work/s6/post_<job>.npz), read-only. Usage: python s6_fetch_class.py J397 [J398 ...]
import os, re, subprocess, sys
PY = sys.executable; S = 'eval_rep1/scripts'
PD = '/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2'
env = {**os.environ, 'KUBECONFIG': os.path.expanduser('~/.kube/cluster-oidc.yaml')}
for job in sys.argv[1:]:
    ls = subprocess.run(['kubectl', '-n', 'diffuse', 'exec', 'cryosparc-master-0', '--', 'ls', f'{PD}/{job}'], stdin=subprocess.DEVNULL,
                        capture_output=True, text=True, env=env, timeout=300, check=True).stdout.split()
    vols = [f for f in ls if re.match(rf'{job}_class_\d+_\d+_volume\.mrc$', f)]
    it = max(int(f.split('_')[3]) for f in vols); vols = sorted(f for f in vols if int(f.split('_')[3]) == it)
    subprocess.run([PY, f'{S}/s6_pull.py', f'eval_rep1/maps/s6/{job}'] + [f'{job}/{f}' for f in vols], check=True)
    if not os.path.exists(f'eval_rep1/work/s6/post_{job}.npz'):
        subprocess.run([PY, f'{S}/s6_pull_meta.py', f'eval_rep1/work/s6/post_{job}.npz', job, 'particles_all_classes', 'uid', 'alignments3D_multi/class_posterior'], check=True)
    print('FETCHED', job, len(vols), 'classes, iteration', it, flush=True)
