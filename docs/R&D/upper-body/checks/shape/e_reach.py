"""straight tool ways to each lock ring while it is being closed: 300 directions, tool = cylinder of 3 mm and finger = 10 mm, 40 mm long"""
from e_order import *
from d_locks import K
nice()
import lib; 
rg=np.random.default_rng(0); D=rg.normal(size=(300,3)); D/=np.linalg.norm(D,axis=1)[:,None]
for k,(r,dc,f,m,p,ax) in K.items():
    i=next(i for i,s in enumerate(ORD) if s['parts']==[r]); s=ORD[i]; pose=s.get('pose_deg') or {}
    st=[x for x in (s.get('against') or standing(i)[0]) if x!=r]
    if i<238 and i>=194: st=[x for x in st if x in PARTS and PARTS[x]['module']=='arm']
    if 240<=i<268: st=[x for x in st if x in PARTS and PARTS[x]['module']=='head']
    p=np.array(p,float); ax=np.array(ax,float)/np.linalg.norm(ax); R=posed(r,pose); b=bb(R); 
    top=max(float(v@ax) for v in np.asarray(R.to_mesh().vert_properties)[:,:3]); c=p+ax*(top-p@ax+0.3)
    O=[]
    for x in st:
        q=posed(x,pose) if pose else sm(x); bx=bb(q)
        if hit((c-45,c+45),bx): O.append(q^m3.Manifold.cube((90,90,90)).translate((c-45).tolist()))
    res={}
    for nm,rad in (('tool 3 mm',1.5),('finger 10 mm',5.0)):
        ok=[]
        for d in D:
            if d@ax<0.05: continue
            u=np.cross(d,[1,0,0] if abs(d[0])<.9 else [0,1,0]); u/=np.linalg.norm(u); w=np.cross(d,u); free=True
            for t in [None]+list(np.arange(8)*np.pi/4):
                o=c+d*(rad*np.sqrt(1/(max(d@ax,.05)**2)-1)+0.05)*(1 if t is not None else 0)+(0 if t is None else rad*(np.cos(t)*u+np.sin(t)*w))
                if any(q.ray_cast(o.tolist(),(o+d*40).tolist()) for q in O): free=False; break
            if free: ok.append(round(float(np.degrees(np.arccos(min(1,d@ax)))),0))
        res[nm]=(len(ok),'smallest angle to the axis',min(ok) if ok else None)
    print(i+1,k,res,flush=True)
