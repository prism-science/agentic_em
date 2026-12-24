#!/usr/bin/env bash
# F8: cryoFILTER infer on a few micrographs (GPU), filter a small particle set, bring it back as an External job.
set -u
cs load-output J15 particles --to-pod f8/particles.cs
pod run 'set -e; cd $WORK_DIR/f8; P=/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853
python3 - <<EOF
from cryosparc.dataset import Dataset
import os
d = Dataset.load("particles.cs")
mics = sorted(set(d["location/micrograph_path"].tolist()))[:3]
os.makedirs("mics", exist_ok=True)
for m in mics:
    dst = os.path.join("mics", os.path.basename(m))
    if not os.path.exists(dst): os.symlink(os.path.join("$P", m), dst)
print(len(d), "particles on", len(set(d["location/micrograph_path"].tolist())), "micrographs; using", [os.path.basename(m)[:40] for m in mics])
EOF
timeout 1500 cryofilter infer --input mics --output-dir masks --device cuda --particle-file particles.cs --filtered-particle-file filtered.cs --allow-unmatched-particles 2>&1 | grep -viE "warn|^\s*$" | tail -6
ls masks | head -5; python3 -c "from cryosparc.dataset import Dataset; print(\"filtered rows\", len(Dataset.load(\"filtered.cs\")))"'
J=$(cs external-create --title "F8 cryoFILTER filtered picks"); echo "external job $J"
cs external-add-input "$J" particle particles J15.particles --slots location
cs external-add-output "$J" particle filtered --slots location --passthrough particles
cs external-save "$J" filtered --from-pod f8/filtered.cs
cs job "$J" | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['status'],{k:(v['type'],v['items']) for k,v in d['outputs'].items()})"
