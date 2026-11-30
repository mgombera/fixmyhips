import trimesh, sys
def pack(out, names):
    s=trimesh.Scene()
    for n in names:
        m=trimesh.load(n if n.endswith('.ply') else (f'part_{n}.ply' if n not in ('pelvis','femur') else f'{n}.ply'))
        nm=n.split('/')[-1].replace('.ply','').replace('part_','').replace('_baked','')
        s.add_geometry(m,node_name=nm,geom_name=nm)
    s.export(out)
if __name__=='__main__': pack(sys.argv[1],sys.argv[2:])
