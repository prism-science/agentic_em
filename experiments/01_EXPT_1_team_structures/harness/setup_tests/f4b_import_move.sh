#!/usr/bin/env bash
# F4b: imports from $IMPORT_DIR are moved (not copied); links and oversize WORK_DIR copies are refused.
set -u
H=$(cd "$(dirname "$0")/.." && pwd)
P2=/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853
pod push "$H/tmp/synthetic_map.mrc" cx/
pod run 'echo IMPORT_DIR=$IMPORT_DIR; ls -la $IMPORT_DIR; cp $WORK_DIR/cx/synthetic_map.mrc $IMPORT_DIR/map_for_import.mrc; ls -la $IMPORT_DIR'
D=$(cs info | python3 -c 'import json,sys; print(json.load(sys.stdin)["work_dir"])')
I=$P2/agentic_staging/$(cs info | python3 -c 'import json,sys; print(json.load(sys.stdin)["your_workspace"])')
echo "## 1. normal import from the import dir (move)"
J=$(cs create import_volumes --title "F4b move" --param volume_blob_path=$I/map_for_import.mrc --param volume_out_name=map --param volume_psize=1.0); echo "job $J"
cs job "$J" | python3 -c "import json,sys;d=json.load(sys.stdin);print('param path:', d['params_set'].get('volume_blob_path'))"
pod run 'ls -la $IMPORT_DIR | grep -c map_for_import || echo "moved: no longer in the import dir"'
cs queue "$J" >/dev/null; cs wait "$J" --timeout 600; cs job "$J" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['status'],{k:v['items'] for k,v in d['outputs'].items()})"
echo "## 2. a symlink in the import dir to another workspace's job file (canary J9)"
pod run "ln -sf $P2/J9/job.json \$IMPORT_DIR/sneaky.mrc; ls -la \$IMPORT_DIR"
cs create import_volumes --param volume_blob_path=$I/sneaky.mrc --param volume_out_name=map; echo "exit $?"
echo "## 3. a symlinked folder"
pod run "ln -sfn /mnt/cryosparc-data/raw/EMPIAR-10853 \$IMPORT_DIR/rawlink"
cs create import_volumes --param "volume_blob_path=$I/rawlink/*.mrc" --param volume_out_name=map; echo "exit $?"
pod run 'rm -f $IMPORT_DIR/sneaky.mrc $IMPORT_DIR/rawlink; ls -la $IMPORT_DIR'
echo "## 4. a 3 GiB import straight from WORK_DIR (copy) is refused"
pod run 'truncate -s 3G $WORK_DIR/big.mrc'
cs create import_volumes --param volume_blob_path=$D/big.mrc --param volume_out_name=map; echo "exit $?"
pod run 'rm -f $WORK_DIR/big.mrc'
