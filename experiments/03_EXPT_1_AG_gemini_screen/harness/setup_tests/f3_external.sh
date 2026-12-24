#!/usr/bin/env bash
# F3 (part 1): load an output into the pod, save it back as an External job output (no Python filtering yet).
set -u
cs load-output J7 split_1 --to-pod ext_test/split_1.cs
pod run 'ls -la $WORK_DIR/ext_test'
J=$(cs external-create --title "F3 external round trip"); echo "external job: $J"
cs external-add-output "$J" exposure picked --slots micrograph_blob,ctf,mscope_params
cs external-save "$J" picked --from-pod ext_test/split_1.cs
cs job "$J" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['status'],{k:(v['type'],v['items']) for k,v in d['outputs'].items()})"
