import numpy as np, trimesh, scipy.ndimage as ndi
rng=np.random.default_rng(7)
def fib_dirs(n):
    i=np.arange(n)+0.5; phi=np.arccos(1-i/n); th=np.pi*(1+5**0.5)*i   # hemisphere (z>0) Fibonacci
    return np.c_[np.cos(th)*np.sin(phi),np.sin(th)*np.sin(phi),np.cos(phi)]
def bake(name,sub=1,vox=0.0006,nd=48,maxd=0.035):
    m=trimesh.load(f'{name}.ply')
    for _ in range(sub):
        v,f=trimesh.remesh.subdivide_loop(m.vertices,m.faces,iterations=1); m=trimesh.Trimesh(v,f)
    # light smoothing keeps the original shape but removes facet ridges
    trimesh.smoothing.filter_taubin(m,lamb=0.5,nu=-0.53,iterations=8)
    V=m.vertices; Nn=m.vertex_normals
    # occupancy grid of the bone itself (self-occlusion only, so it holds with either bone hidden)
    lo=V.min(0)-maxd; shape=np.ceil((V.max(0)+maxd-lo)/vox).astype(int)+1
    vg=m.voxelized(vox).fill(); occ=np.zeros(shape,bool)
    pts=vg.points; idx=np.round((pts-lo)/vox).astype(int); occ[tuple(idx.T)]=True
    occ=ndi.binary_dilation(occ,iterations=1)
    H=fib_dirs(nd); ao=np.zeros(len(V))
    steps=np.linspace(0.0012,maxd,34)
    for c0 in range(0,len(V),4000):
        v=V[c0:c0+4000]; n=Nn[c0:c0+4000]
        t1=np.cross(n,[0,0,1.]); bad=np.linalg.norm(t1,axis=1)<1e-3; t1[bad]=np.cross(n[bad],[0,1.,0]); t1/=np.linalg.norm(t1,axis=1)[:,None]; t2=np.cross(n,t1)
        D=H[None,:,0,None]*t1[:,None]+H[None,:,1,None]*t2[:,None]+H[None,:,2,None]*n[:,None]   # (k,nd,3)
        hit=np.zeros(D.shape[:2]); 
        for s in steps:
            q=v[:,None]+n[:,None]*0.0009+D*s; ii=np.round((q-lo)/vox).astype(int)
            ii=np.clip(ii,0,np.array(shape)-1); h=occ[ii[...,0],ii[...,1],ii[...,2]]
            hit=np.maximum(hit,h*(1-s/maxd)**0.25)
        ao[c0:c0+4000]=1-(hit*H[:,2]).sum(1)/H[:,2].sum()
    ao=np.clip(ao,0,1)
    # smooth AO over the surface
    nb=m.vertex_neighbors
    for _ in range(3): ao=0.5*ao+0.5*np.array([ao[n_].mean() for n_ in nb])
    # subtle bone texture: low-frequency mottling + fine grain
    def vnoise(P,freq):
        g=np.floor(P*freq).astype(int); f=P*freq-g; f=f*f*(3-2*f)
        def h(i): return (np.sin((i[...,0]*127.1+i[...,1]*311.7+i[...,2]*74.7))*43758.5453)%1.0
        acc=0
        for dx in (0,1):
            for dy in (0,1):
                for dz in (0,1):
                    w=(f[:,0] if dx else 1-f[:,0])*(f[:,1] if dy else 1-f[:,1])*(f[:,2] if dz else 1-f[:,2])
                    acc=acc+w*h(g+np.array([dx,dy,dz]))
        return acc
    tex=0.6*vnoise(V,120)+0.4*vnoise(V,520)
    shade=(0.42+0.58*ao**1.3)*(0.955+0.07*(tex-0.5))
    # glTF vertex colours are linear: store grey shade (material colour supplies the bone tint)
    c=np.clip(shade,0,1); col=np.c_[c,c,c,np.ones_like(c)]
    m.visual.vertex_colors=(col*255).astype(np.uint8)
    m.export(f'{name}_baked.ply'); print(name,len(m.faces),'tris AO min/mean',round(ao.min(),2),round(ao.mean(),2))
bake('femur',sub=1); bake('pelvis',sub=1)
