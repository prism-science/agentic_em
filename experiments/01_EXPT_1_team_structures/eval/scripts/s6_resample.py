# Section 6 test 6 (claim A): resample class volumes from another arm's frame onto arm1's J225 class-volume grid (arm1
# unflipped particle frame), via the 7S8L model frame, exactly as s6_masks.py does for masks.
# Usage (ChimeraX): "s6_resample.py <src frame> <out dir> <file> [<file> ...]"   frames as in s6_masks.py
import os, sys, numpy as np
from chimerax.core.commands import run
src_frame, outd = sys.argv[1], sys.argv[2]; files = sys.argv[3:]
s = open('eval_rep1/scripts/s6_masks.py').read(); sys.argv = ['x']; exec(s[:s.index('out = {}')])
os.makedirs(outd, exist_ok=True)
REF = 'eval_rep1/maps/s6/J225/J225_class_00_00019_volume.mrc'
for f in files:
    v = place(f, src_frame); g = place(REF, 'arm1_J203')
    r = one(run(session, f'volume resample #{v.id_string} onGrid #{g.id_string}'))
    u = one(run(session, f'volume flip #{r.id_string} axis z'))
    run(session, f'save {outd}/{os.path.basename(f)} models #{u.id_string}'); run(session, 'close #2-1000'); print('RESAMPLED', f, flush=True)
