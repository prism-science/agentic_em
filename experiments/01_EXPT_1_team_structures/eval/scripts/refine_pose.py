# Local rigid refinement of the placed 7S8L using receptor chain R only (peptide moves with it, never fitted itself).
import json, sys, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place
start = json.load(open('eval_rep1/out/fits3.json'))
jobs = json.load(open(sys.argv[1]))   # file: {name: [map, start_key]}
out = json.load(open('eval_rep1/out/poses.json')) if __import__('os').path.exists('eval_rep1/out/poses.json') else {}
for name, (path, key) in jobs.items():
    run(session, 'close')
    mdl = run(session, 'open eval_rep1/ref/7S8L.cif')[0]
    v = run(session, f'open {path}')[0]
    if start[key].get('flip'):
        fv = run(session, 'volume flip #2 axis z modelId 3'); run(session, 'close #2'); run(session, 'rename #3 id #2')
    mdl.position = Place(matrix=np.array(start[key]['model_pos']))
    ca = mdl.atoms.filter((mdl.atoms.names == 'CA') & (mdl.atoms.chain_ids == 'R'))
    p0 = ca.scene_coords.copy()
    f = run(session, f'fitmap #1/R inMap #2 resolution 3 metric correlation moveWholeMolecules true')
    f = f[0] if isinstance(f, list) else f
    shift = float(np.sqrt(((ca.scene_coords - p0) ** 2).sum(1).mean()))
    out[name] = {'map': path, 'flip': bool(start[key].get('flip')), 'model_pos': mdl.position.matrix.tolist(), 'corr_R_res3': round(f.correlation(), 4),
                 'moved_rmsd_A': round(shift, 2), 'start': key}
    run(session, f'save eval_rep1/out/model_{name}.cif models #1 relModel #2')
    print('POSE', name, out[name]['corr_R_res3'], 'moved', out[name]['moved_rmsd_A'], flush=True)
json.dump(out, open('eval_rep1/out/poses.json', 'w'), indent=1)
