# EXPT_2 port of EXPT_1 scripts/s34_frame.py (method identical).
# Membrane frame of 7S8L (model coordinates): normal = mean direction of the 7 TM helix axes (first principal axis of each
# helix's CA atoms, signs aligned), pointing from the intracellular (G protein) side to the extracellular side.
# Only difference from EXPT_1: the model is read read-only from EXPT_1's viz/ tree (same deposited coordinates),
# via MODEL in scripts/maplist.py.
# Out: out/s34_frame.json. Run: chimerax --nogui --offscreen --exit --script eval_rep1/scripts/s34_frame.py
import json, numpy as np
from chimerax.core.commands import run
E = 'eval_rep1'
exec(open(f'{E}/scripts/maplist.py').read())
TM = [(30, 57), (64, 95), (103, 133), (144, 167), (177, 211), (219, 245), (256, 280)]
m = run(session, f'open {MODEL}')[0]
ca = m.atoms.filter((m.atoms.names == 'CA') & (m.atoms.chain_ids == 'R'))
gp = m.atoms.filter(m.atoms.chain_ids == 'B').coords.mean(0); rc = ca.coords.mean(0)
ax = []
for a, b in TM:
    X = ca.filter((ca.residues.numbers >= a) & (ca.residues.numbers <= b)).coords
    v = np.linalg.svd(X - X.mean(0))[2][0]; ax.append(v if v @ (rc - gp) > 0 else -v)
n = np.mean(ax, 0); n /= np.linalg.norm(n)
tilt = [float(np.degrees(np.arccos(abs(v @ n)))) for v in ax]
json.dump({'normal_model_frame': n.tolist(), 'receptor_centre': rc.tolist(), 'helix_tilts_deg': tilt}, open(f'{E}/out/s34_frame.json', 'w'), indent=1)
print('FRAME', n.round(3), [round(t) for t in tilt])
