import json, numpy as np
from chimerax.core.commands import run
M='eval_rep1/maps'
T=[('arm2_J264',f'{M}/arm2/deliverables/J264_consensus/J264_map_unsharpened.mrc','',60,'correlation'),
   ('arm3_J265',f'{M}/arm3/deliverables/map1_consensus_J265/J265_008_volume_map.mrc','',60,'correlation'),
   ('arm1_J203',f'{M}/arm1/deliverables/parent_all_particles_J203/J203_local_refine.mrc','/R',250,'cam')]
res={}
for name,path,sel,ns,metric in T:
  for flip in (False,True):
    run(session,'close')
    mdl=run(session,'open eval_rep1/ref/7S8L.cif')[0]
    v=run(session,f'open {path}')[0]
    tid='2'
    if flip:
        fv=run(session,'volume flip #2 axis z modelId 3'); tid='3'; run(session,'close #2')
    fits=run(session,f'fitmap #1{sel} inMap #{tid} resolution 4 metric {metric} moveWholeMolecules true search {ns} radius 200')
    ca=mdl.atoms.filter((mdl.atoms.names=='CA')&(mdl.atoms.chain_ids=='R'))
    P=[]
    for f in fits[:6]:
        f.place_models(session); P.append(ca.scene_coords.copy())
    rms=[round(float(np.sqrt(((p-P[0])**2).sum(1).mean())),1) for p in P]
    fits[0].place_models(session)
    key=f'{name}_{"flip" if flip else "orig"}'
    res[key]={'scores':[round(f.correlation() if metric!='overlap' else f.overlap(),4) for f in fits[:6]],'rmsd':rms,'model_pos':mdl.position.matrix.tolist(),'map':path,'flip':flip}
    print('FIT3',key,res[key]['scores'],res[key]['rmsd'],flush=True)
json.dump(res,open('eval_rep1/out/fits3.json','w'),indent=1)
