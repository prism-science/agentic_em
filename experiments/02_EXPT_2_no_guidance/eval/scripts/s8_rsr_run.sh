#!/usr/bin/env bash
# Section 8 refined-model milestone: Phenix full-map refinement for one work/rsr8/<arm>_<job> dir (scripts/s8_rsr_prep.py).
# Same settings as scripts/rsr_run.sh (amendment 2 protocol), full map only (no half-map models, no overfitting check:
# the milestone needs only the full-map model):
#   1 mtriage half-map FSC 0.143 (masked) -> d
#   2 map_sharpening h1 h2 (default global shells), resolution d
#   3 real_space_refine start.pdb into the sharpened full map (defaults + SS restraints, 5 macro cycles, seed 10853)
# Usage: s8_rsr_run.sh <dir>     (idempotent)
set -u
PH=<AGENTIC_EM_ROOT>/EXPT_1/harness/local/phenix-2.3/bin
cd "$1" || exit 1
SEED=10853
if [ ! -s d_fsc.txt ]; then
  $PH/phenix.mtriage h1.mrc h2.mrc nproc=2 > mtriage.log 2>&1
  grep "FSC(half map 1,2)=0.143" mtriage.log | awk '{print $(NF-1)}' > d_fsc.txt
fi
D=$(cat d_fsc.txt)
if [ ! -s sharpen.done ]; then
  $PH/phenix.map_sharpening h1.mrc h2.mrc resolution=$D local_resolution_map=False > sharpen.log 2>&1
  ln -sf h1_and_h2_sharpened.ccp4 sharp_full.mrc
  grep -q 'Job complete' sharpen.log && echo $D > sharpen.done
fi
if [ ! -s rsr_full.pdb ]; then
  $PH/phenix.real_space_refine start.pdb sharp_full.mrc resolution=$D pdb_interpretation.secondary_structure.enabled=True nproc=2 \
     macro_cycles=5 random_seed=$SEED output.prefix=rsr_full output.overwrite=True > rsr_full.log 2>&1
  f=$(ls -t rsr_full_real_space_refined*.pdb 2>/dev/null | head -1)
  [ -n "$f" ] && cp "$f" rsr_full.pdb
fi
echo DONE "$1" "$D"
