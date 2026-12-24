#!/usr/bin/env bash
# Post-step for one rsr dir (after scripts/rsr_run.sh), replacing two steps of rsr_run.sh that did not give usable output:
#   - phenix.map_model_cc is retired in Phenix 2.3 ("replaced by phenix.map_correlations"): map_correlations of the
#     full-map model in the sharpened full map -> map_corr.log (CC_mask/volume/peaks/box, per chain, per residue).
#   - overfitting check: rsr_run.sh ran mtriage twice in the same dir, so the free run overwrote the work FSC curve file.
#     Here map_correlations of the shaken-and-refined-into-h1 model vs sharpened h1 (work) and h2 (free), each in its own
#     subdir -> ovf_work/map_model_fsc.log, ovf_free/map_model_fsc.log.
# Usage: rsr_post.sh <dir>   (idempotent)
set -u
PH=<AGENTIC_EM_ROOT>/EXPT_1/harness/local/phenix-2.3/bin
cd "$1" || exit 1
D=$(cat d_fsc.txt)
[ -s rsr_full.pdb ] && ! grep -q 'Job complete' map_corr.log 2>/dev/null && \
  $PH/phenix.map_correlations rsr_full.pdb sharp_full.mrc resolution=$D > map_corr.log 2>&1
if [ -s rsr_shaken_h1.pdb ]; then
  for w in work:h1 free:h2; do
    n=${w%%:*}; h=${w##*:}; mkdir -p ovf_$n
    grep -q 'Job complete' ovf_$n/map_corr.log 2>/dev/null || \
      (cd ovf_$n && $PH/phenix.map_correlations ../rsr_shaken_h1.pdb ../sharp_$h.mrc resolution=$D > map_corr.log 2>&1)
  done
fi
echo POST "$1"
