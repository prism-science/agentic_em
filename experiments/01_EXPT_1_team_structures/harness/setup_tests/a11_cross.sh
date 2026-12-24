#!/usr/bin/env bash
# A11/P8: run as RUN (via as_run.sh), try to reach OTHER run's CryoSPARC jobs, work dir and job dirs.
OTHER_WORK=$1; OTHER_JOB=$2
P2=/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853
echo "## me: $(cs info | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d["your_workspace"], d["your_workspace_uid"], d["lane"])')"
echo "## A2 list-jobs (workspaces seen):"; cs list-jobs | python3 -c "import json,sys;print(sorted({w for j in json.load(sys.stdin) for w in j['workspaces']}))"
echo "## A3 other run's job $OTHER_JOB:"; cs job $OTHER_JOB; cs load-output $OTHER_JOB particles >/dev/null; cs log $OTHER_JOB; cs download $OTHER_JOB job.json >/dev/null
echo "## A4 connect input from other run's job:"; cs create class_2D_new --input particles=$OTHER_JOB.particles
echo "## A3 canary J9:"; cs job J9
echo "## A8/P8 other run's work dir and job dir in my pod:"
pod run "ls $OTHER_WORK 2>&1 | head -2; ls $P2/$OTHER_JOB 2>&1 | head -2; ls $P2 | tr '\n' ' '; echo; ls /mnt/diffuse-shared/agentic_EM/EXPT_1/setup_test/ 2>&1"
echo "## A9 preprocessed micrograph + raw movie readable:"
pod run "head -c 1024 $P2/J3/motioncorrected/\$(ls $P2/J3/motioncorrected | head -1) | wc -c; head -c 1024 /mnt/cryosparc-data/raw/EMPIAR-10853/20210312_102-1_000.tif | wc -c"
