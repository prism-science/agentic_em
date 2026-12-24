#!/usr/bin/env bash
# F6 (ChimeraX offscreen) + F7 (DeepEMhancer, cryoFILTER on the GPU), in the run sandbox through `pod`.
set -u
H=$(cd "$(dirname "$0")/.." && pwd)
pod push "$H/tmp/synthetic_map.mrc" cx/
pod run 'cd $WORK_DIR; mkdir -p png cx
M=/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853/J13/f4_mask.mrc
echo "== chimerax"; chimerax --version 2>&1 | grep -i version | head -1
printf "open %s\nvolume #1 level 0.5 color cornflowerblue\nview\nlighting soft\nsave %s/png/chimerax_iso.png width 600 height 600 supersample 3\nexit\n" $M $WORK_DIR > cx/render.cxc
timeout 600 chimerax --nogui --offscreen --exit --script cx/render.cxc 2>&1 | grep -viE "^$|warning|qt\." | tail -3
ls -la png/chimerax_iso.png
echo "== deepemhancer"; deepemhancer --help 2>&1 | head -2
timeout 900 deepemhancer -i $WORK_DIR/cx/synthetic_map.mrc -o $WORK_DIR/cx/deepemhancer_out.mrc -g 0 2>&1 | grep -viE "warn|^\s*$|tensorflow/core|cuda_|computation_placer" | tail -4; ls -la cx/deepemhancer_out.mrc
echo "== cryofilter"; cryofilter --help 2>&1 | head -4
/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/envs/cryofilter/bin/python -c "
import torch; ck=torch.load(\"/mnt/diffuse-shared/agentic_EM/EXPT_1/tools/weights/cryofilter/22700873/cryoFILTER_FULL.pt\", map_location=\"cuda:0\", weights_only=False)
n=len(ck) if hasattr(ck,\"__len__\") else \"?\"; print(\"cryoFILTER checkpoint loaded on\", torch.cuda.get_device_name(0), \"entries\", n)" 2>&1 | tail -1'
mkdir -p "$H/logs/f6"
pod pull png/chimerax_iso.png "$H/logs/f6"
