#!/usr/bin/env bash
# F5 / P7 / H9 setup test (setup_test workspace only): a tiny 2D pipeline on 20 micrographs, ending in an
# interactive Select 2D job. Values are arbitrary test settings, not processing advice; agents never see them.
set -u
log(){ echo "[$(date +%T)] $*"; }
run(){ local J=$1; cs queue "$J" >/dev/null && cs wait "$J" --timeout 7200; cs job "$J" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['uid'],d['type'],d['status'],{k:v['items'] for k,v in d['outputs'].items()})"; }
A=$(cs create exposure_sets --title "F5 20 mics" --param set_split_size=20 --input exposures_A=J5.exposures); log "subset $A"; run $A
B=$(cs create blob_picker_gpu --title "F5 blob" --param diameter=100 --param diameter_max=150 --input micrographs=$A.split_0); log "blob $B"; run $B
C=$(cs create extract_micrographs_multi --title "F5 extract" --param box_size_pix=256 --param bin_size_pix=64 --input micrographs=$B.micrographs --input particles=$B.particles); log "extract $C"; run $C
D=$(cs create class_2D_new --title "F5 2D" --param class2D_K=10 --input particles=$C.particles); log "2D $D"; run $D
E=$(cs create select_2D --title "F5 select" --input particles=$D.particles --input templates=$D.class_averages); log "select $E"
cs queue $E; sleep 60; cs job $E | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['uid'],d['status'])"
echo "F5_JOBS A=$A B=$B C=$C D=$D E=$E"
