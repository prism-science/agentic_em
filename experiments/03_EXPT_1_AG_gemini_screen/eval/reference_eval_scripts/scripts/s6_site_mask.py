# Section 6: save the claim-A regions (site, pocket, TM core, J201 focus) in arm1's UNFLIPPED particle frame (320 px,
# 0.91 A) so class volumes from CryoSPARC can be compared without ChimeraX. Reuses the region code of s6_claimA_maps.py.
# Out: work/s6/arm1_regions.npz. Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s6_site_mask.py
import sys, numpy as np
sys.argv = ['x', 'none', 'none']
src = open('eval_rep1/scripts/s6_claimA_maps.py').read(); exec(src[:src.index('fr = np.sqrt(')])
np.savez_compressed('eval_rep1/work/s6/arm1_regions.npz', site=site[::-1], pocket=pocket[::-1], tmcore=tmcore[::-1], focus=focus[::-1], px=stn)
print('SAVED', int(site.sum()), int(focus.sum()))
