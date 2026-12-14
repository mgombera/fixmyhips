"""After-surgery femur: deepen the anterolateral head-neck offset (osteoplasty) so the FADIR motion
(flexion 90, adduction 20, internal rotation 30) clears the repaired labrum, sutures and anchors by MARGIN.
The cut is a smooth bump (max of Gaussians) on the neck only; the articular head is never touched."""
import numpy as np, trimesh
from scipy.spatial import cKDTree
MARGIN=0.0015; HR=0.0255; SIG=0.0035
F=trimesh.load('femur_baked.ply', process=False)
V=F.vertices.copy(); N=F.vertex_normals.copy(); n=len(V); TV=cKDTree(V)
obst=np.vstack([trimesh.load(f'part_{p}.ply').vertices for p in ('labrum_repaired','sutures','anchors')]); TO=cKDTree(obst)
def Rx(f): f=np.radians(-f); return np.array([[1,0,0],[0,np.cos(f),-np.sin(f)],[0,np.sin(f),np.cos(f)]])
def Ry(a): a=np.radians(a); return np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
P=[]
for p in np.linspace(0.55,1,19):
    flex=90*min(1,p/0.6); k=max(0,(p-0.6)/0.4); P.append(Ry(20*k)@Rx(flex)@Ry(30*k))
r=np.linalg.norm(V,axis=1); edit=(r>HR+0.0005)&(r<HR+0.014)
fade=np.clip((r-HR-0.0005)/0.0025,0,1)       # blend smoothly from the head edge
cut=np.zeros(n)
def clearance(c):
    W=V-N*c[:,None]; return np.min([TO.query(W@R.T)[0] for R in P],axis=0)
for it in range(15):
    d=clearance(cut); need=np.where(edit,np.maximum(MARGIN-d,0),0)
    print(it,'worst %.2f mm'%(d[edit].min()*1000))
    if need.max()<5e-5: break
    src=np.where(need>0)[0]
    add=np.zeros(n)
    for i in src:
        idx=TV.query_ball_point(V[i],3*SIG)
        g=np.exp(-np.sum((V[idx]-V[i])**2,1)/(2*SIG**2))*need[i]*1.2
        add[idx]=np.maximum(add[idx],g)
    cut=cut+add*fade*edit
V2=V-N*cut[:,None]
trimesh.Trimesh(V2,F.faces,vertex_colors=F.visual.vertex_colors,process=False).export('femur_after_baked.ply')
d=clearance(cut)
print('cut max %.2f mm over %d vertices; min clearance %.2f mm'%(cut.max()*1000,(cut>1e-4).sum(),d[edit].min()*1000))
print('min clearance anywhere on femur beyond head %.2f mm'%(d[r>HR+0.0005].min()*1000))
