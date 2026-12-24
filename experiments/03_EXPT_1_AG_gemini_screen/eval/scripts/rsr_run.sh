#!/usr/bin/env bash
# Phenix 2.3 real-space refinement pipeline for one map dir (eval_rep1/work/rsr/<key>).
# Identical protocol to EXPT_1 and EXPT_2 (seed 10853, SS restraints, 5 macro cycles, half-map error + overfit check).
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
  ln -sf h1_sharpened.ccp4 sharp_h1.mrc
  ln -sf h2_sharpened.ccp4 sharp_h2.mrc
  grep -q 'Job complete' sharpen.log && echo "$D" > sharpen.done
fi
for m in full h1 h2; do
  if [ ! -s rsr_${m}.pdb ]; then
    $PH/phenix.real_space_refine start.pdb sharp_${m}.mrc resolution=$D pdb_interpretation.secondary_structure.enabled=True nproc=2 \
       macro_cycles=5 random_seed=$SEED output.prefix=rsr_${m} output.overwrite=True > rsr_${m}.log 2>&1
    f=$(ls -t rsr_${m}_real_space_refined*.pdb 2>/dev/null | head -1)
    [ -n "$f" ] && cp "$f" rsr_${m}.pdb
  fi
done
if [ ! -s overfit.json ] && [ -s rsr_full.pdb ]; then
  $PH/phenix.pdbtools rsr_full.pdb modify.sites.shake=0.5 random_seed=$SEED output.file_name=shaken.pdb > shake.log 2>&1
  $PH/phenix.real_space_refine shaken.pdb sharp_h1.mrc resolution=$D pdb_interpretation.secondary_structure.enabled=True nproc=2 \
     macro_cycles=5 random_seed=$SEED output.prefix=rsr_shaken_h1 output.overwrite=True > rsr_shaken_h1.log 2>&1
  f=$(ls -t rsr_shaken_h1*real_space_refined*.pdb 2>/dev/null | head -1)
  [ -n "$f" ] && cp "$f" rsr_shaken_h1.pdb
  echo '{}' > overfit.json
fi
if [ ! -s molprobity.out ] && [ -s rsr_full.pdb ]; then
  $PH/phenix.molprobity rsr_full.pdb output.prefix=molprobity > molprobity.log 2>&1
fi
if [ -s rsr_full.pdb ] && ! grep -q 'Job complete' map_corr.log 2>/dev/null; then
  $PH/phenix.map_correlations rsr_full.pdb sharp_full.mrc resolution=$D > map_corr.log 2>&1
fi
if [ -s rsr_shaken_h1.pdb ]; then
  for w in work:h1 free:h2; do
    n=${w%%:*}
    h=${w##*:}
    mkdir -p ovf_$n
    grep -q 'Job complete' ovf_$n/map_corr.log 2>/dev/null || \
      (cd ovf_$n && $PH/phenix.map_correlations ../rsr_shaken_h1.pdb ../sharp_$h.mrc resolution=$D > map_corr.log 2>&1)
  done
fi
echo DONE "$1"
