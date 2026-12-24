# EXPT_2 Section 6: BYTE-IDENTICAL port of EXPT_1 harness/eval_rep1/scripts/s6_pull.py (verified by
# sha256 against the original). Both experiments read the same P4 project directory, so there is
# nothing experiment-specific in it; keeping it identical keeps the transfers comparable.
# Section 6: copy files from the P4 project directory, read-only, sha256-verified, in 64 MB chunks.
# Usage: python eval_rep1/scripts/s6_pull.py <dest_dir> <path relative to project dir> ...   (skips files already verified)
import hashlib, os, subprocess, sys
KC = os.path.expanduser('~/.kube/cluster-oidc.yaml'); CH = 64 << 20
PD = '/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853-v2'
env = {**os.environ, 'KUBECONFIG': KC}
import time
def ex(cmd, dest=None):
    n0 = os.path.getsize(dest) if dest else 0
    for t in range(6):
        if dest:
            with open(dest, 'r+b') as f: f.truncate(n0)                  # drop partial bytes of a failed attempt
        try: return ex1(cmd, dest)
        except Exception as e: err = e; time.sleep(10 * (t + 1))
    raise err
def ex1(cmd, dest=None):
    a = ['kubectl', '-n', 'diffuse', 'exec', 'cryosparc-master-0', '--', 'sh', '-c', cmd]
    if dest:
        with open(dest, 'ab') as f: subprocess.run(a, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.DEVNULL, env=env, timeout=600, check=True)
    else: return subprocess.run(a, stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=600, check=True).stdout.decode()
dest = sys.argv[1]; os.makedirs(dest, exist_ok=True)
for rel in sys.argv[2:]:
    dst = f'{dest}/{os.path.basename(rel)}'
    sha, size = ex(f"sha256sum {PD}/{rel} | cut -d' ' -f1; stat -c %s {PD}/{rel}").split(); size = int(size)
    if os.path.exists(dst + '.sha256') and open(dst + '.sha256').read().strip() == sha: continue
    for attempt in range(3):
        open(dst, 'wb').close()
        for off in range(0, size, CH):
            with open(dst, 'r+b') as f: f.truncate(off)              # a failed chunk may have written partial bytes
            ex(f'dd if={PD}/{rel} iflag=skip_bytes,count_bytes skip={off} count={min(CH, size - off)} bs=4M 2>/dev/null', dst)
        if hashlib.sha256(open(dst, 'rb').read()).hexdigest() == sha: break
    else: raise RuntimeError(f'sha mismatch {dst}')
    open(dst + '.sha256', 'w').write(sha); print('OK', rel, size, flush=True)
