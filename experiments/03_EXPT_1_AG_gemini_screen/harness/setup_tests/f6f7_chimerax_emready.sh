#!/usr/bin/env bash
# F6 (ChimeraX offscreen isosurface) and F7 (EMReady on the GPU), in the run sandbox through `pod`.
set -u
H=$(cd "$(dirname "$0")/.." && pwd)
pod run 'set -e; cd $WORK_DIR; mkdir -p png cx
M=/mnt/cryosparc-data/projects/cryoSPARC_projects/CS-agenticem-processing-empiar-10853/J13/f4_mask.mrc
chimerax --version 2>&1 | head -1
printf "open %s\nvolume #1 level 0.5 color cornflowerblue\nview\nlighting soft\nsave %s/png/chimerax_iso.png width 600 height 600 supersample 3\nexit\n" $M $WORK_DIR > cx/render.cxc
chimerax --nogui --offscreen --exit --script cx/render.cxc 2>&1 | grep -viE "^$|warning" | tail -3
ls -la png/chimerax_iso.png
echo "== EMReady"; EMReady.sh --version
timeout 900 EMReady.sh $M $WORK_DIR/cx/emready_out.mrc -g 0 2>&1 | tail -4; ls -la cx/emready_out.mrc'
mkdir -p "$H/tmp/f6pull"
pod pull png/chimerax_iso.png "$H/tmp/f6pull"
