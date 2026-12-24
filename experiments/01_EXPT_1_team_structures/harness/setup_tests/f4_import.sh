#!/usr/bin/env bash
# F4: import a volume made in WORK_DIR as a mask; also check the EMDB fetch refusal.
set -u
pod push "$(dirname "$0")/../tmp/f4_mask.mrc" masks/
J=$(cs create import_volumes --title "F4 import mask" --param volume_blob_path="$(cs info | python3 -c 'import json,sys;print(json.load(sys.stdin)["work_dir"])')/masks/f4_mask.mrc" --param volume_out_name=mask --param volume_psize=3.64)
echo "import job: $J"; cs queue "$J"; cs wait "$J" --timeout 600 || true
cs job "$J" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['status'],d['lane'],{k:(v['type'],v['items']) for k,v in d['outputs'].items()})"
cs log "$J" --tail 5
echo "### EMDB fetch refused"; cs create import_volumes --param emdb_id=24896; echo "exit $?"
