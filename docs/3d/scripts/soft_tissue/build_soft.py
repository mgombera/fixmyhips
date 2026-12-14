import numpy as np, trimesh, json
from scipy.interpolate import splprep, splev
L=json.load(open('landmarks.json'))
F=trimesh.load('femur.ply'); P=trimesh.load('pelvis.ply')
HR=L['femoral_head']['radius']; AC=np.array(L['acetabulum']['center']); AR=L['acetabulum']['radius']
RIM=np.array(L['acetabular_rim']['points']); RN=np.array(L['acetabular_rim']['plane_normal']); RN/=np.linalg.norm(RN)
RC=np.array(L['acetabular_rim']['plane_centroid']); NAX=np.array(L['femoral_neck_axis']); NAX/=np.linalg.norm(NAX)
N=len(RIM); MM=0.001
sm=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
unit=lambda a:a/np.linalg.norm(a,axis=-1,keepdims=True)
OUT={}
def grid_mesh(V,closed_u=False):
    """V: (nu,nv,3) structured grid -> triangle mesh (u rows, v columns)."""
    nu,nv,_=V.shape; f=[]
    us=range(nu if closed_u else nu-1)
    for i in us:
        i2=(i+1)%nu
        for j in range(nv-1):
            a,b,c,d=i*nv+j,i2*nv+j,i2*nv+j+1,i*nv+j+1
            f+= [[a,b,c],[a,c,d]]
    return trimesh.Trimesh(V.reshape(-1,3),np.array(f),process=False)
# ---------------- rim spline (periodic) ----------------
tck,_=splprep(RIM.T,s=N*(0.0004**2),per=1)
def rim_at(s):  # s in rim-index units (0..N), periodic
    u=(np.asarray(s)/N)%1.0; p=np.array(splev(u,tck)).T; d=np.array(splev(u,tck,der=1)).T
    return p,unit(d)
def frame(s):
    p,T=rim_at(s); R=p-RC; R-=np.outer(R@RN,RN); R=unit(R); U=np.tile(RN,(len(p),1))
    U=unit(U-np.einsum('ij,ij->i',U,T)[:,None]*T); R=unit(np.cross(T,U)); 
    # make R point outward (away from socket centre)
    flip=np.einsum('ij,ij->i',R,p-RC)<0; R[flip]*=-1
    return p,T,R,U
# ---------------- labrum ----------------
def profile(h, base_in=1.3, base_out=2.6, apex_in=2.0, n=28, rc=0.7):
    """Rounded triangle in (r,u) mm: base on the rim, apex leaning over the joint."""
    A=np.array([-base_in,-0.7]); B=np.array([base_out,-0.7]); C=np.array([-apex_in,h])
    poly=[A,B,C]; pts=[]
    for k in range(3):
        P0,P1,P2=poly[k-1],poly[k],poly[(k+1)%3]
        a=unit(P0-P1); b=unit(P2-P1); ang=np.arccos(np.clip(a@b,-1,1))
        dcut=rc/np.tan(ang/2); s0=P1+a*dcut; s1=P1+b*dcut
        cen=P1+unit(a+b)*rc/np.sin(ang/2)
        t0=np.arctan2(*(s0-cen)[::-1]); t1=np.arctan2(*(s1-cen)[::-1])
        dt=(t1-t0+np.pi)%(2*np.pi)-np.pi
        for t in np.linspace(t0,t0+dt,n//3): pts.append(cen+rc*np.array([np.cos(t),np.sin(t)]))
    return np.array(pts)
def labrum(s0,s1,steps,mode='intact'):
    S=np.linspace(s0,s1,steps); p,T,R,U=frame(S)
    # height by position: tallest anterosuperiorly (around idx 44), smaller posteriorly, tapered at the notch ends
    ang=(S%N)/N*2*np.pi; ant_sup=np.cos(ang-(44/N)*2*np.pi)
    h=4.2+0.9*ant_sup
    ends=sm((S-s0)/3.0)*sm((s1-S)/3.0); h=h*(0.35+0.65*ends)
    w=0.55+0.45*ends
    rings=[]
    tear=np.zeros(len(S))
    if mode=='torn':
        # detached segment around idx 40..48(0): lifted off the rim with a cleft at the base
        c=39.3; tear=sm((4.6-np.abs(S-c))/1.6)  # centred about 1:00, spanning about 12:00 to 2:15
    rng=np.random.default_rng(3)
    noise=np.convolve(rng.normal(0,1,len(S)+20),np.ones(9)/9,'same')[10:-10]
    for k in range(len(S)):
        pr=profile(h[k],base_in=1.3*w[k],base_out=2.6*w[k],apex_in=2.0*w[k])
        if tear[k]>0:
            pr=pr+np.array([0.9,1.4])*tear[k]                 # lifted away from the bone
            pr[:,0]+=0.25*noise[k]*tear[k]; pr[:,1]*=1+0.08*noise[k]*tear[k]
        V=p[k]+np.outer(pr[:,0]*MM,R[k])+np.outer(pr[:,1]*MM,U[k])
        rings.append(V)
    V=np.array(rings)
    if mode=='intact': np.save('labrum_sections.npy',V); np.save('labrum_S.npy',S)
    # keep clear of the femoral head + its cartilage (suction seal)
    r=np.linalg.norm(V,axis=-1); lim=HR+0.0021; m=r<lim; V[m]=V[m]/r[m][:,None]*lim
    M=grid_mesh(np.concatenate([V,V[:,:1]],1))
    # end caps
    caps=[]
    for e in (0,len(S)-1):
        c=V[e].mean(0); base=len(M.vertices)+len(caps)*0
    verts=[M.vertices]; faces=[M.faces]; off=len(M.vertices)
    for e,flip in ((0,True),(len(S)-1,False)):
        ring=V[e]; c=ring.mean(0); idx=np.arange(len(ring))
        verts.append(np.vstack([ring,c])); fc=np.c_[idx,np.roll(idx,-1),np.full(len(ring),len(ring))]+off
        faces.append(fc[:,::-1] if flip else fc); off+=len(ring)+1
    m=trimesh.Trimesh(np.vstack(verts),np.vstack(faces)); m.merge_vertices(); m.fix_normals()
    return m,S,tear
# labrum runs from idx 17 forward to idx 9 (+48) : horseshoe, open at the inferior notch
LAB_A,LAB_B,ST=17.0,9.0+N,360
OUT['labrum_repaired'],_,_=labrum(LAB_A,LAB_B,ST,'intact')
torn,S,tear=labrum(LAB_A,LAB_B,ST,'torn')
# split the torn labrum into intact (blue) and torn (red) parts by section
nprof=len(profile(5.0))
sec=np.arange(len(torn.vertices))//(nprof+1)  # approx section index per ring vertex
fs=sec[torn.faces].max(1); fs=np.clip(fs,0,len(S)-1)
tf=tear[fs]>0.02
OUT['labrum_tear']=trimesh.Trimesh(torn.vertices,torn.faces[tf]); OUT['labrum_intact']=trimesh.Trimesh(torn.vertices,torn.faces[~tf])
for k in ('labrum_tear','labrum_intact'): OUT[k].remove_unreferenced_vertices()
# ---------------- acetabular cartilage (lunate horseshoe) ----------------
D=-RN  # deep axis of the socket
e1=unit(np.cross(D,[0,1,0])); e2=np.cross(D,e1)
def sph(az,pol,r,c=AC,d=D):
    return c+r[...,None]*(np.cos(pol)[...,None]*d+np.sin(pol)[...,None]*(np.cos(az)[...,None]*e1+np.sin(az)[...,None]*e2))
rel=RIM-AC; ru=unit(rel)
rim_az=np.arctan2(ru@e2,ru@e1); rim_pol=np.arccos(np.clip(ru@D,-1,1))
order=np.argsort(rim_az)
def rimpol(az): return np.interp(az,rim_az[order],rim_pol[order],period=2*np.pi)
notch_a=np.arctan2(ru[10]@e2,ru[10]@e1); notch_b=np.arctan2(ru[16]@e2,ru[16]@e1)
# horseshoe from the notch end (16) going around to the notch start (10), away from the notch
a0=notch_b; a1=notch_a
if a1<=a0: a1+=2*np.pi
# check direction: midpoint must not be in the notch
mid=(a0+a1)/2; 
if abs(((mid-rim_az[13]+np.pi)%(2*np.pi))-np.pi)<0.5: a0,a1=a1,a0+2*np.pi
NA,NV=260,30
AZ=np.linspace(a0,a1,NA); s=np.linspace(0,1,NV)
pol_out=rimpol(AZ)-0.0016/AR                          # stop just inside the bony rim (under the labrum)
fossa=np.radians(22)+np.radians(9)*np.cos(AZ-(a0+a1)/2)   # fossa larger toward the notch
pol_in=np.minimum(fossa,pol_out-np.radians(14))
POL=pol_in[:,None]+(pol_out-pol_in)[:,None]*s[None,:]
horn=sm((AZ-a0)/np.radians(16))*sm((a1-AZ)/np.radians(16))
th=0.0019*sm(s/0.22)*sm((1-s)/0.18)*(0.55+0.45*horn)[:,None]*(0.35+0.65*sm(s/0.5))**0+0.0
# thicker superiorly (weight-bearing dome)
supw=0.85+0.25*np.clip(((sph(AZ,POL[:,NV//2],np.full(NA,AR))-AC)@np.array([0,1,0]))/AR,0,1)
th=th*supw[:,None]
Rr=AR+0.00025-th
V=sph(AZ[:,None]+0*POL,POL,Rr)
cartA=grid_mesh(V); cartA.fix_normals()
# normals should face the femoral head (toward the socket centre)
if (cartA.face_normals*(AC-cartA.triangles_center)).sum(1).mean()<0: cartA.invert()
OUT['cartilage_acetabulum']=cartA
# ---------------- femoral head cartilage ----------------
Pz=-NAX                                  # dome pole (away from the neck)
f1=unit(np.cross(Pz,[0,0,1])); f2=np.cross(Pz,f1)
NA2,NP2=240,70
phimax=np.arccos(-0.40)                  # articular margin about 0.4 HR down the neck
AZ2=np.linspace(0,2*np.pi,NA2,endpoint=False); PH=np.linspace(0,phimax,NP2)
A2,PH2=np.meshgrid(AZ2,PH,indexing='ij')
dirs=np.cos(PH2)[...,None]*Pz+np.sin(PH2)[...,None]*(np.cos(A2)[...,None]*f1+np.sin(A2)[...,None]*f2)
fov=unit(np.array([0.85,-0.45,-0.25]))
fang=np.arccos(np.clip(dirs@fov,-1,1))
thf=0.0017*sm((phimax-PH2)/np.radians(14))*sm((fang-np.radians(6))/np.radians(6))
thf*=0.85+0.25*np.clip(dirs@np.array([0,1,0]),0,1)
Vf=dirs*(HR-0.0003+thf)[...,None]
cartF=grid_mesh(Vf,closed_u=True)
# close the pole: grid starts at PH=0 (all rows share the pole point) -> merge
cartF.merge_vertices(); cartF.update_faces(cartF.nondegenerate_faces()); cartF.fix_normals()
if (cartF.face_normals*cartF.triangles_center).sum(1).mean()<0: cartF.invert()
OUT['cartilage_femoral']=cartF
for k,m in OUT.items():
    print(k,len(m.faces),'tris'); m.export(f'part_{k}.ply')
