"""tweezer tip 1.2 mm thick, 35 mm long: which points of the ring (top face and rim) can it touch in a straight way while the ring is closed"""
from e_order import *
from d_locks import K
nice()
rg=np.random.default_rng(1); D=rg.normal(size=(500,3)); D/=np.linalg.norm(D,axis=1)[:,None]
for k in ('waist','shoulder','neck','crunch'):
    r,dc,f,m,p,ax=K[k]; i=next(i for i,s in enumerate(ORD) if s['parts']==[r]); s=ORD[i]; pose=s.get('pose_deg') or {}
    st=[x for x in (s.get('against') or standing(i)[0]) if x!=r]; p=np.array(p,float); ax=np.array(ax,float)
    R=posed(r,pose); g=R.to_mesh(); t=trimesh.Trimesh(np.asarray(g.vert_properties)[:,:3],np.asarray(g.tri_verts),process=False); P,fi=trimesh.sample.sample_surface(t,220,seed=2); N=t.face_normals[fi]
    O=[]
    for x in st:
        q=posed(x,pose) if pose else sm(x)
        if hit((p-42,p+42),bb(q)): O.append(q^m3.Manifold.cube((84,84,84)).translate((p-42).tolist()))
    ok=0; angs=[]; dirs=set()
    for a,n in zip(P,N):
        got=False
        for j,d in enumerate(D):
            if d@n<0.25: continue
            u=np.cross(d,[1,0,0] if abs(d[0])<.9 else [0,1,0]); u/=np.linalg.norm(u); w=np.cross(d,u); o=a+n*0.65+d*0.3
            if any(q.ray_cast((o+0.6*(np.cos(t_)*u+np.sin(t_)*w)).tolist(),(o+0.6*(np.cos(t_)*u+np.sin(t_)*w)+d*35).tolist()) for t_ in (0,1.57,3.14,4.71) for q in O): continue
            if R.ray_cast(o.tolist(),(o+d*35).tolist()): continue
            got=True; dirs.add(j)
        ok+=got
    dd=np.array([D[j] for j in dirs]) if dirs else np.zeros((0,3)); print(i+1,k,'standing near',len(O),'points of the ring reached: %d of %d'%(ok,len(P)),'directions',len(dirs),'mean',dd.mean(0).round(2).tolist() if len(dd) else None,'angle to axis from',round(float(np.degrees(np.arccos(np.clip((dd@ax).max(),-1,1)))),0) if len(dd) else None,flush=True)
