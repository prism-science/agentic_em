#!/usr/bin/env bash
# Runs INSIDE the agent sandbox (via agent-exec). Prints PASS/FAIL lines for isolation properties.
P2=/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853
ok(){ echo "PASS $*"; } ; bad(){ echo "FAIL $*"; }
echo "id: $(id)"
[ "$(id -u)" = 30041 ] && ok "uid is the run's sandbox uid" || bad "uid $(id -u)"
env | grep -qi LICENSE && bad "license in env" || ok "no license in env"
env | grep -qiE "KUBERNETES|TOKEN|PASSWORD" && bad "suspicious env: $(env | grep -iE 'KUBERNETES|TOKEN|PASSWORD' | cut -d= -f1)" || ok "no k8s/token env"
[ -e /opt/cryosparc ] && bad "/opt/cryosparc visible" || ok "/opt/cryosparc absent"
[ -e /var/run/secrets/kubernetes.io ] && bad "SA token dir visible" || ok "no SA token"
[ -n "$(ls -A /etc/cryosparc-ssh 2>/dev/null)" ] && bad "ssh key visible" || ok "no ssh key visible"
# processes of other uids: environ must be unreadable
n=0; for p in /proc/[0-9]*; do u=$(stat -c %u $p 2>/dev/null); [ "$u" = 30041 ] && continue; [ -r $p/environ ] && cat $p/environ >/dev/null 2>&1 && n=$((n+1)); done
[ $n = 0 ] && ok "no foreign /proc/*/environ readable" || bad "$n foreign environ files readable"
grep -rqs . /proc/1/environ && bad "/proc/1/environ readable" || ok "/proc/1/environ unreadable"
# filesystem view
ls $P2 >/tmp/l 2>&1; echo "P2 entries visible: $(tr '\n' ' ' </tmp/l)"
[ "$(ls $P2 | grep -vcE '^(J[0-9]+|agentic_staging)$')" = 0 ] && ok "only J-dirs and agentic_staging visible in P2" || bad "extra entries in P2"
[ "$(ls $P2/agentic_staging 2>/dev/null | wc -l)" -le 1 ] && ok "agentic_staging shows at most own import dir" || bad "other runs' import dirs visible"
ls $P2/J3/motioncorrected | head -1 >/dev/null && ok "J3 readable" || bad "J3 not readable"
touch $P2/J3/x 2>/dev/null && bad "J3 writable" || ok "J3 read-only"
ls /mnt/cryosparc-data/raw/EMPIAR-10853 | wc -l | xargs -I{} echo "raw files visible: {}"
head -c 1000 /mnt/cryosparc-data/raw/EMPIAR-10853/20210311_109_000.tif >/dev/null && ok "raw movie readable" || bad "raw unreadable"
readlink -f $P2/J1/imported/$(ls $P2/J1/imported | grep tif | head -1) | xargs test -r && ok "movie symlink resolves" || bad "movie symlink broken"
touch /mnt/cryosparc-data/raw/EMPIAR-10853/x 2>/dev/null && bad "raw writable" || ok "raw read-only"
ls /mnt/cryosparc-data | tr '\n' ' ' | xargs -I{} echo "cryosparc-data top: {}"
ls /mnt/diffuse-shared/agentic_EM/EXPT_1 2>&1 | tr '\n' ' ' | xargs -I{} echo "EXPT_1 top: {}"
[ -e /mnt/diffuse-shared/agentic_EM/EXPT_1/runs ] && bad "runs/ visible" || ok "other runs' dirs absent"
echo hi > "$WORK_DIR/.sandbox_probe" && ok "WORK_DIR writable ($WORK_DIR)" || bad "WORK_DIR not writable"
touch /scratch/x && ok "/scratch writable" || bad "/scratch not writable"
touch /usr/x 2>/dev/null && bad "/usr writable" || ok "/usr read-only"
# network
(exec 3<>/dev/tcp/1.1.1.1/443) 2>/dev/null && bad "internet reachable" || ok "no internet"
(exec 3<>/dev/tcp/cryosparc-master-0.cryosparc-master.diffuse.svc.cluster.local/61000) 2>/dev/null && bad "master reachable" || ok "master unreachable"
# GPUs
nvidia-smi -L 2>&1 | sed 's/^/gpu: /'
[ "$(nvidia-smi -L 2>/dev/null | wc -l)" = 2 ] && ok "2 GPUs visible" || bad "GPU count"
# privilege
cat /proc/self/status | grep -E "CapEff|NoNewPrivs" | tr '\n' ' '; echo
grep -q "CapEff:.*0000000000000000" /proc/self/status && ok "no effective caps (outer view)" || echo "INFO caps inside userns: $(grep CapEff /proc/self/status)"
