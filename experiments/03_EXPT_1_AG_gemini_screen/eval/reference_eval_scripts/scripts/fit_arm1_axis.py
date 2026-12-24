# Constrained exhaustive fit for arm1: align 7S8L TM-bundle axis with the axis of arm1's own TMD cylinder mask (J199),
# scan rotation about the axis (5 deg) x axis direction (2) x hand (2), local rigid refinement each, score = correlation at 4 A.
import sys, json, numpy as np
from chimerax.core.commands import run
from chimerax.geometry import Place, rotation, translation
D='eval_rep1/maps/arm1/deliverables'
hand=sys.argv[1]
run(session,'close')
m=run(session,'open eval_rep1/ref/7S8L.cif')[0]
v=run(session,f'open {D}/parent_all_particles_J203/J203_local_refine.mrc')[0]
k=run(session,f'open {D}/masks/mask_refine_and_fsc_TMD_pocket_J199.mrc')[0]
run(session,'volume multiply #2,3 modelId 4'); run(session,'close #2')
if hand=='flip':
    run(session,'volume flip #4 axis z modelId 5'); run(session,'volume flip #3 axis z modelId 6'); run(session,'close #4,3')
    run(session,'rename #5 id #4'); run(session,'rename #6 id #3')
vm=session.models.list(model_id=(4,))[0]; km=session.models.list(model_id=(3,))[0]
# mask axis (PCA of voxels > 0.5) in scene coords
a=km.full_matrix(); idx=np.argwhere(a>0.5)[:, ::-1].astype(float)            # x,y,z indices
xyz=km.data.ijk_to_xyz_transform.transform_points(idx); xyz=km.scene_position.transform_points(xyz)
c_mask=xyz.mean(0); w,V=np.linalg.eigh(np.cov((xyz-c_mask).T)); ax_mask=V[:,-1]
# model TM axis: CA of helical receptor residues
ca=m.atoms.filter((m.atoms.names=='CA')&(m.atoms.chain_ids=='R'))
hel=ca.filter(np.array([r.ss_type==1 for r in ca.residues]))
p=hel.scene_coords; c_mod=p.mean(0); w2,V2=np.linalg.eigh(np.cov((p-c_mod).T)); ax_mod=V2[:,-1]
def align(u,v):
    u=u/np.linalg.norm(u); v=v/np.linalg.norm(v); c=np.cross(u,v); s=np.linalg.norm(c); d=float(np.dot(u,v))
    if s<1e-8: return Place() if d>0 else rotation(np.cross(u,[1,0,0]) if abs(u[0])<0.9 else np.cross(u,[0,1,0]),180)
    return rotation(c, np.degrees(np.arctan2(s,d)))
res=[]
base=m.position
for sgn in (1,-1):
    R0=align(ax_mod, sgn*ax_mask)
    for ang in range(0,360,5):
        T=translation(c_mask)*rotation(sgn*ax_mask,ang)*R0*translation(-c_mod)
        m.position=T*base
        f=run(session,'fitmap #1/R inMap #4 resolution 4 metric correlation moveWholeMolecules true'); f=f[0] if isinstance(f,list) else f
        res.append((round(f.correlation(),4),sgn,ang,m.position.matrix.tolist(),hel.scene_coords.copy()))
res.sort(key=lambda x:-x[0])
b=res[0][4]
print('AXIS',hand,[(r[0],r[1],r[2],round(float(np.sqrt(((r[4]-b)**2).sum(1).mean())),1)) for r in res[:8]],flush=True)
json.dump({'hand':hand,'corr':res[0][0],'model_pos':res[0][3]},open(f'eval_rep1/out/arm1_axis_{hand}.json','w'))
