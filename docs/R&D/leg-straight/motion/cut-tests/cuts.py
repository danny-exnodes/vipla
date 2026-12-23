import sys; sys.path.insert(0,str(__import__("pathlib").Path(__file__).parent)); sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight/motion")
from vis import *; import sim, time, os, pickle
import manifold3d as mf
from concurrent.futures import ProcessPoolExecutor, as_completed
TARGET={"knee flex":[13,17,22,30,45,60,75,90,105],"knee extend":[5,10,15],"ankle_pitch toe_up":[5,10,15,20,30],"ankle_pitch toe_down":[5,10,15,20,30,40],
 "ankle_roll outward":[5,10,15,20,30],"ankle_roll inward":[5,10,15,20],"hip forward":[30,60,90],"hip rearward":[30,60,90]}
RESIN={"thigh_bone","knee_block","carrier_out","carrier_in","shin_bone","servo_clamp_top","servo_clamp_mid","ankle_cross","foot_riser","foot_base"}
KIN=json.load(open(G/"geo/kinematics.json"))
SHIFT=[np.zeros(3)]+[0.3*s*e for e in np.eye(3) for s in (1,-1)]
_L=None
def init():
    global _L,_V,_N,_B
    _L=sim.Leg(G/"geo"); _V=views(KIN); _N=json.load(open(G.parent.parent/"singlejoints/buf/names.json"))
    _B={k:[np.load(G.parent.parent/f"singlejoints/buf/{k.replace(' ','_')}_{s}.npy",mmap_mode="r") for s in ("z1","z2","i1")] for k in _V}
def cuttable(n): return n!="assumed_hip_servo" and (_L.group[n]!="frame" or n in RESIN) 
def visible(n,cut,rest):
    """largest changed area in mm2 when part n is replaced by 'rest': (concept views, ring views, names)"""
    m=rest.to_mesh(); V=np.asarray(m.vert_properties)[:,:3].astype(float); T=np.asarray(m.tri_verts).astype(np.int32)
    b=np.array(cut.bounding_box()); C=sim.corners(b[:3]-.3,b[3:]+.3); idx=_N.index(n); best={"concept":(0.0,""),"ring":(0.0,"")}
    for k,(M,w,h,mm) in _V.items():
        q=np.c_[C,np.ones(8)]@M.T; q=q[:,:2]/q[:,2:]
        x0,y0=np.maximum(0,np.floor(q.min(0))-1).astype(int); x1=min(w,int(q[:,0].max())+3); y1=min(h,int(q[:,1].max())+3)
        if x1<=x0 or y1<=y0: continue
        z1,z2,i1=(a[y0:y1,x0:x1] for a in _B[k])
        mine=i1==idx
        if not mine.any(): continue
        _,z=raster(V,T,M,int(x0),int(y0),int(x1-x0),int(y1-y0))
        new=np.maximum(z,z2); d=np.where(new>0,1/np.maximum(new,1e-9),1e9)-1/np.where(z1>0,z1,1e9)
        a=float((mine&(np.abs(d)>0.1)).sum())*mm*mm; g="concept" if k.startswith("concept") else "ring"
        if a>best[g][0]: best[g]=(round(a,2),k)
    return best
def side(n,cut):
    v=float(cut.volume())
    if v<0.005: return None
    A=_L.g(n)[0]; rest=A-cut; big=max(cut.decompose(),key=lambda m:m.volume()); b=np.array(big.bounding_box())
    c=(b[:3]+b[3:])/2; l=sim.ap(_L.leg,c); pieces=[p.volume() for p in rest.decompose() if p.volume()>0.05]
    o=dict(volume_mm3=round(v,2),share_of_part_pct=round(100*v/float(A.volume()),2),largest_piece_size_mm=np.round(b[3:]-b[:3],1).tolist(),
      place=f"{'outer' if l[0]>0 else 'inner'} {abs(l[0]):.0f}, {'front' if l[1]>0 else 'rear'} {abs(l[1]):.0f} from the leg axis, {c[2]:.0f} above the floor",
      pieces_left=len(pieces),pieces_before=len([1 for p in A.decompose() if p.volume()>0.05]))
    o["changed_area_mm2"]={k:dict(largest=x[0],view=x[1]) for k,x in visible(n,cut,rest).items()}
    return o
def job(t):
    jd,a,b,touch,clear,run=t; j,d=jd.split(); L=_L; g=1 if d==sim.JOINTS[j][0] else -1
    A,B=L.g(a)[0],L.g(b)[0]; end=abs(L.mech.limit(j,g)[0]); Ts=[x for x in TARGET[jd] if x<=end]; first=touch if touch is not None else clear
    acc={(s,w):mf.Manifold() for s in "ab" for w in ("raw","margin")}; res={}; gear={a,b}==set(sim.GEAR["parts"])
    pts=sorted({*np.arange(0,Ts[-1]+.01,1.0),*Ts}); buf={k:[] for k in acc}
    start=max(0,min(x for x in (touch,clear) if x is not None)-1) if clear is not None or touch is not None else 0
    for v in pts:
        if v>=start and v>0:
            T=L.mech.pose(**{j:g*v})[0]; inv=np.linalg.inv(T[L.body[a]]); R=inv@T[L.body[b]]
            if L.near(a,b,R,0.35):
                BR=B.transform(R[:3])
                for i,s in enumerate(SHIFT):
                    I=A^(BR.translate(s.tolist()) if i else BR)
                    if I.is_empty(): continue
                    if gear: I=I-L.lens[1].transform((inv@T["knee_block"])[:3])
                    Rb=np.linalg.inv(R)
                    # b's side: b moved by s meets a  <=>  b meets a moved by -s; carried back into b
                    Ib=(I.translate((-s).tolist()) if i else I).transform(Rb[:3])
                    if i==0: buf["a","raw"].append(I); buf["b","raw"].append(Ib)
                    buf["a","margin"].append(I); buf["b","margin"].append(Ib)
        if v in Ts:
            for k in acc:
                if buf[k]: acc[k]=mf.Manifold.batch_boolean([acc[k]]+buf[k],mf.OpType.Add); buf[k]=[]
            if v<=first: continue
            o={}
            for s,n in (("a",a),("b",b)):
                if cuttable(n): o[n]={w:side(n,acc[s,w]) for w in ("raw","margin")}
            res[int(v)]=o
            pickle.dump({s+w:np.array(1) for s,w in acc},open(os.devnull,"wb"))
    # keep the raw cut meshes at every target is too large: the largest target's cuts are rebuilt later if needed
    return jd,a,b,res
if __name__=="__main__":
    t0=time.time(); tasks=[]; old=json.load(open(G/"cuts_old.json")); 
    for jd in TARGET:
        r=json.load(open(G/f"peel_{jd.replace(' ','_')}.json")); q=json.load(open(G.parent.parent/f"singlejoints/peel_{jd.replace(' ','_')}.json")); o={(x["a"],x["b"]):abs(x["angle"]) for x in q["list"]}
        for x in r["list"]:
            k=x["a"],x["b"]; a=abs(x["angle"])
            if jd.startswith("hip") and a<90 or any(a<t<=o.get(k,999) for t in TARGET[jd]): tasks.append((jd,*k,a,None if x["clear_angle"] is None else abs(x["clear_angle"]),x["bearing"]))
    print(len(tasks),"pairs",flush=True)
    with ProcessPoolExecutor(7,initializer=init) as e:
        for f in as_completed([e.submit(job,t) for t in tasks]):
            jd,a,b,res=f.result(); old[jd]=[q for q in old[jd] if (q["a"],q["b"])!=(a,b)]+[dict(a=a,b=b,at={str(k):v for k,v in res.items()})]; print(jd,a,b,list(res),round(time.time()-t0),flush=True)
    json.dump(old,open(G/"cuts.json","w"))
