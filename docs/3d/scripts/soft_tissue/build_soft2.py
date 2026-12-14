import numpy as np, trimesh, json
from scipy.interpolate import splprep, splev
exec(open('build_soft.py').read())
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
Y=np.array([0,1.,0]); Z=np.array([0,0,1.])
sup=Y-(Y@NAX)*NAX; sup/=np.linalg.norm(sup); ant=np.cross(NAX,sup)
if ant@Z<0: ant=-ant
ray=trimesh.ray.ray_triangle.RayMeshIntersector(F)
def neck_radius(t,psi):
    """Distance from the neck axis to the femur surface at axial t (m) and clock angle psi (deg, 0=12:00, 90=3:00 anterior)."""
    t=np.atleast_1d(t); psi=np.atleast_1d(psi)
    T,PS=np.broadcast_arrays(t,psi)
    d=np.cos(np.radians(PS))[...,None]*sup+np.sin(np.radians(PS))[...,None]*ant
    o=T[...,None]*NAX
    origins=(o).reshape(-1,3); dirs=d.reshape(-1,3)
    r=np.full(len(origins),np.nan)
    for b0 in range(0,len(origins),1500):
        o_=origins[b0:b0+1500]; d_=dirs[b0:b0+1500]
        loc,ir,_=ray.intersects_location(o_,d_,multiple_hits=False)
        if len(ir): r[b0+ir]=np.linalg.norm(loc-o_[ir],axis=1)
    return r.reshape(T.shape)
# ---------------- cam (anterolateral head-neck junction, about 11:30 to 2:30) ----------------
PSI=np.linspace(-30,95,251); TT=np.linspace(0.15*HR,1.30*HR,140)
TG,PG=np.meshgrid(TT,PSI,indexing='ij')
RB=neck_radius(TG,PG)
RB=np.where(np.isnan(RB),np.nanmedian(RB),RB)
from scipy.ndimage import gaussian_filter
RB=gaussian_filter(RB,1.2)
CEN=45.0  # about 1:30 on the head-neck junction
arc=np.radians(PG-CEN)*RB                       # arc length around the neck (m)
g=np.exp(-0.5*((arc/0.0085)**2+((TG-0.63*HR)/(0.16*HR))**2))
ga=1.0
amp=0.0042*g
SINK=0.0007
dO=amp-SINK
dirs=np.cos(np.radians(PG))[...,None]*sup+np.sin(np.radians(PG))[...,None]*ant
VO=TG[...,None]*NAX+dirs*(RB+dO)[...,None]
VI=TG[...,None]*NAX+dirs*(RB-0.0012)[...,None]
# keep only cells whose outer surface is above the bone anywhere; jagged grid edge sits under the bone
keep=dO>0
cellk=keep[:-1,:-1]|keep[1:,:-1]|keep[:-1,1:]|keep[1:,1:]
def gridfaces(nu,nv,mask,flip=False):
    f=[]
    for i in range(nu-1):
        for j in range(nv-1):
            if not mask[i,j]: continue
            a,b,c,d=i*nv+j,(i+1)*nv+j,(i+1)*nv+j+1,i*nv+j+1
            f+= [[a,c,b],[a,d,c]] if flip else [[a,b,c],[a,c,d]]
    return np.array(f)
nu,nv=VO.shape[:2]
fo=gridfaces(nu,nv,cellk); fi=gridfaces(nu,nv,cellk,True)+nu*nv
cam=trimesh.Trimesh(np.vstack([VO.reshape(-1,3),VI.reshape(-1,3)]),np.vstack([fo,fi])); cam.remove_unreferenced_vertices(); cam.fix_normals()
cam.export('part_cam.ply'); print('cam',len(cam.faces),'max mm',round(amp.max()*1000,2))
# ---------------- pincer (anterosuperior rim overcoverage) ----------------
def sweep(S,prof_fn,close=True):
    p,T,R,U=frame(S); rings=[]
    for k in range(len(S)):
        pr=prof_fn(k); rings.append(p[k]+np.outer(pr[:,0]*MM,R[k])+np.outer(pr[:,1]*MM,U[k]))
    V=np.array(rings); m=grid_mesh(np.concatenate([V,V[:,:1]],1))
    verts=[m.vertices]; faces=[m.faces]; off=len(m.vertices)
    for e,flip in ((0,True),(len(S)-1,False)):
        ring=V[e]; c=ring.mean(0); idx=np.arange(len(ring))
        verts.append(np.vstack([ring,c])); fc=np.c_[idx,np.roll(idx,-1),np.full(len(ring),len(ring))]+off
        faces.append(fc[:,::-1] if flip else fc); off+=len(ring)+1
    mm=trimesh.Trimesh(np.vstack(verts),np.vstack(faces)); mm.merge_vertices(); mm.fix_normals(); return mm
Sp=np.linspace(37.0,48.0+3.0,160)
tp=sm((Sp-37)/3.0)*sm((51-Sp)/3.0)
th_=np.linspace(0,np.pi,24)
def pincer_prof(k):
    h=2.6*tp[k]+0.15; w=3.2*(0.4+0.6*tp[k])
    # lens of bone on the outer rim, beneath and just outside the labrum base
    x=np.cos(th_)*w; y=np.sin(th_)*h
    pts=np.c_[x+2.2, y-1.4]
    return np.vstack([pts,[[2.2-w,-1.6],[2.2+w,-1.6]]])
pin=sweep(Sp,pincer_prof); pin.export('part_pincer.ply'); print('pincer',len(pin.faces))
# ---------------- anchors and sutures (repaired labrum) ----------------
SEC=np.load('labrum_sections.npy'); SS=np.load('labrum_S.npy')
OUT_LAB=OUT['labrum_repaired'] if 'labrum_repaired' in OUT else trimesh.load('part_labrum_repaired.ply')
ANCH=[36.5,39.5,42.5]
parts=[]; sut=[]
def tube_path(pts,r,n=10):
    pts=np.asarray(pts); T=unit(np.gradient(pts,axis=0))
    ref=np.array([0,0,1.]) if abs(T[0]@[0,0,1])<0.9 else np.array([1.,0,0])
    rings=[]; nprev=unit(np.cross(T[0],ref))
    for k in range(len(pts)):
        nk=unit(nprev-(nprev@T[k])*T[k]); bk=np.cross(T[k],nk); nprev=nk
        a=np.linspace(0,2*np.pi,n,endpoint=False)
        rings.append(pts[k]+r*(np.outer(np.cos(a),nk)+np.outer(np.sin(a),bk)))
    V=np.array(rings); m=grid_mesh(np.concatenate([V,V[:,:1]],1))
    # cap the ends
    verts=[m.vertices]; faces=[m.faces]; off=len(m.vertices)
    for e,flip in ((0,True),(len(V)-1,False)):
        ring=V[e]; c=ring.mean(0); idx=np.arange(len(ring))
        verts.append(np.vstack([ring,c])); fc=np.c_[idx,np.roll(idx,-1),np.full(len(ring),len(ring))]+off
        faces.append(fc[:,::-1] if flip else fc); off+=len(ring)+1
    mm=trimesh.Trimesh(np.vstack(verts),np.vstack(faces)); mm.fix_normals(); return mm
from scipy.interpolate import make_interp_spline
for s_ in ANCH:
    sval=s_ if s_>=LAB_A else s_+N
    k=int(np.argmin(np.abs(SS-sval)))
    p,T,R,U=[x[0] for x in frame(np.array([sval]))]
    ring=SEC[k]                                   # the labrum cross-section here (3D, ordered around)
    c=ring.mean(0)
    # anchor: in the bone on the capsular side of the rim, just past the labrum base, driven away from the joint
    seat=p+R*0.0042-U*0.0010
    q,_,fid=P.nearest.on_surface([seat]); q=q[0]; n=P.face_normals[fid[0]]
    axis=unit(-n)
    rot=trimesh.geometry.align_vectors([0,0,1],axis)
    head=trimesh.creation.cylinder(radius=0.0013,height=0.0010,sections=24); head.apply_translation([0,0,-0.0001]); head.apply_transform(rot); head.apply_translation(q)
    body=trimesh.creation.cylinder(radius=0.0009,height=0.0028,sections=20); body.apply_translation([0,0,0.0014]); body.apply_transform(rot); body.apply_translation(q)
    parts+=[head,body]
    # suture loop: out of the anchor, up and over the labrum (capsular side, apex, articular side), back under its base to the anchor
    rel=ring-c; ang=np.arctan2(rel@U,rel@R)
    for off in (-0.00075,0.00075):
        rr=ring+T*off
        # offset each ring point outward from the section centre so the suture lies on the surface
        o=rr+unit(rr-(c+T*off))*0.00042
        # walk from the capsular base (max R) over the top to the articular base (min R)
        start=int(np.argmax(rel@R-rel@U*0.3)); 
        order=np.r_[np.arange(start,len(o)),np.arange(0,start)]
        path=o[order]
        # keep the part that goes over the top (u above the base level)
        up=((path-(c+T*off))@U)>-0.0004
        path=path[up]
        ends=[q-axis*0.0005+T*off*0.6]
        pts=np.vstack([ends, path, [p+T*off+R*(-0.0012)-U*0.0013], [p+T*off+R*0.0015-U*0.0016], ends])
        tt=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; tt/=tt[-1]
        keep=np.r_[True,np.diff(tt)>1e-6]; spl=make_interp_spline(tt[keep],pts[keep],k=2)
        sut.append(tube_path(spl(np.linspace(0,1,140)),0.00030,10))
anch=trimesh.util.concatenate(parts); anch.export('part_anchors.ply')
s2=trimesh.util.concatenate(sut); s2.export('part_sutures.ply'); print('anchors',len(anch.faces),'sutures',len(s2.faces))
# ---------------- capsule ----------------
NS=96
Sc=np.linspace(0,N,NS,endpoint=False); pc,Tc,Rc,Uc=frame(Sc)
prox=pc+Rc*0.0055-Uc*0.0022                                  # on the bone just outside the labrum
# distal attachment: intertrochanteric line anteriorly (further down the neck), mid-neck posteriorly
def psi_of(q):
    v=q-(q@NAX)[:,None]*NAX; return np.degrees(np.arctan2(v@ant,v@sup))
ps=psi_of(prox)
tdist=0.040+0.010*np.clip(np.sin(np.radians(ps)),0,1)-0.004*np.clip(-np.sin(np.radians(ps)),0,1)
rd=neck_radius(tdist,ps); rd=np.where(np.isnan(rd),np.nanmedian(rd),rd)
from scipy.ndimage import uniform_filter1d
rd=uniform_filter1d(rd,7,mode='wrap')
dd=np.cos(np.radians(ps))[:,None]*sup+np.sin(np.radians(ps))[:,None]*ant
dist=tdist[:,None]*NAX+dd*(rd+0.0006)[:,None]
ROWS=26
V=np.array([[prox[i]*(1-t)+dist[i]*t for i in range(NS)] for t in np.linspace(0,1,ROWS)])
# push outward so the capsule clears the head, its cartilage and the labrum (envelope around the neck axis)
for it in range(3):
    tq=V@NAX; per=V-tq[...,None]*NAX; rho=np.linalg.norm(per,axis=-1)
    env_head=np.sqrt(np.clip((HR+0.0075)**2-tq**2,0,None))
    psi=np.degrees(np.arctan2(per@ant,per@sup))
    rb=neck_radius(np.clip(tq,0.0,0.06),psi); rb=np.where(np.isnan(rb),0,rb)+0.0015
    env=np.maximum(env_head,rb)
    tt=np.linspace(0,1,ROWS)[:,None]
    need=np.where((tt>0.02)&(tt<0.98),np.maximum(env,rho),rho)
    V=tq[...,None]*NAX+per/np.maximum(rho,1e-9)[...,None]*need[...,None]
    # smooth along rows and around
    from scipy.ndimage import gaussian_filter
    for c in range(3): V[...,c]=gaussian_filter(V[...,c],(1.2,1.0),mode=('nearest','wrap'))
    V[0]=prox; V[-1]=dist
cap=grid_mesh(np.concatenate([V,V[:,:1]],1)); cap.fix_normals(); cap.export('part_capsule.ply'); print('capsule',len(cap.faces))
