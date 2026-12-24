# arm1 J189 consensus: whole-complex global fit in both hands, then local refinement of /R (as fit3.py + refine_pose.py).
import json, numpy as np
from chimerax.core.commands import run
path='eval_rep1/maps/arm1/J189/J189_008_volume_map.mrc'; res={}
for hand in ('orig','flip'):
    run(session,'close'); m=run(session,'open eval_rep1/ref/7S8L.cif')[0]; run(session,f'open {path}')
    if hand=='flip': run(session,'volume flip #2 axis z modelId 3'); run(session,'close #2'); run(session,'rename #3 id #2')
    fits=run(session,'fitmap #1 inMap #2 resolution 4 metric correlation moveWholeMolecules true search 60 radius 200')
    fits[0].place_models(session)
    g=run(session,'fitmap #1/R inMap #2 resolution 3 metric correlation moveWholeMolecules true'); g=g[0] if isinstance(g,list) else g
    res[hand]={'whole_top3':[round(f.correlation(),3) for f in fits[:3]],'corr_R':round(g.correlation(),4),'model_pos':m.position.matrix.tolist()}
    print('J189',hand,res[hand]['whole_top3'],res[hand]['corr_R'],flush=True)
best=max(res,key=lambda k:res[k]['corr_R'])
json.dump({'flip':best=='flip','model_pos':res[best]['model_pos'],'all':{k:{x:v for x,v in r.items() if x!='model_pos'} for k,r in res.items()}},open('eval_rep1/out/arm1_J189_pose.json','w'),indent=1)
print('J189 best',best)
