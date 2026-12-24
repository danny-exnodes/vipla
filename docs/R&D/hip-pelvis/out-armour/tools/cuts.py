"""which visible skin is lost to which motion, and from which angle"""
import sys,pickle,json;sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build")
import importlib.util as iu
_s=iu.spec_from_file_location("sw","D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/out-armour/tools/sweep.py");sw=iu.module_from_spec(_s);_s.loader.exec_module(sw)
import zone_pelvis as zp, trimesh
from zone_pelvis import *
for _k,_v in vars(sw).items():
    if not _k.startswith('__'): globals()[_k]=_v
zp._S.update(np.load("sweep.npz"))
P=zp.raw_parts(); R=zp.scoremesh({n:P[n] for n in("belt_white","belt_gold","belt_liner","crotch_plate","front_cover","rear_plate","crotch_strut","buttock_shell","buttock_rim")},.4)
F=pickle.load(open("frame.pkl","rb"))
def S_(keys,d=.45):
    o=[]
    for n,(b,v,f) in F.items():
        if b in keys:
            m=trimesh.Trimesh(v,f,process=False);p,i=trimesh.sample.sample_surface(m,int(m.area/d**2*2.5),seed=1);o+=[p,p-m.face_normals[i]*.4]
    p=np.concatenate(o);return p[p[:,2]>205]
old=[p for p in THIGH if p not in F]; th=np.concatenate([samp([B+p+".stl" for p in old]),S_(("thigh","flange"))]); yk=S_(("yoke","pitch_horn","yoke_way","pitch_link"))
G=dict(belt_white=zp.BELT,belt_gold=zp.BELT+.15,belt_liner=zp.BELT+1.35,crotch_plate=zp.CROTCH,front_cover=zp.FRONT,rear_plate=zp.REAR,crotch_strut=zp.BELT_STRUT,buttock_shell=zp.BUTT,buttock_rim=zp.BUTT+1.6)
pts={}
for n,m in R.items():
    t=m.tm();q,i=trimesh.sample.sample_surface(t,int(t.area*8),seed=0);k=abs(ev(G[n],q))<.3; 
    if n in("crotch_plate","front_cover","rear_plate"): k&=q[:,0]<0
    pts[n]=q[k]-t.face_normals[i][k]*.3
E_=zp.anyof if 0 else None
print("visible skin mm2 (one side)",{n:round(len(q)/8) for n,q in pts.items()})
yokeparts=("buttock_shell","buttock_rim"); out={}
lo=LO+HH/2
def run(name,poses,part_sel):
    A=np.zeros(N,np.uint8); first={}; 
    for label,Ms in poses:
        for M,w in Ms: mark(A,w,M,LO,HH)
        D=nd.distance_transform_edt(A==0)*HH-.25
        for n in part_sel:
            k=np.rint((pts[n]-lo)/HH).astype(int); g=((k>=0)&(k<N)).all(1); v=np.zeros(len(k)); v[~g]=9; v[g]=D[tuple(k[g].T)]; a=(v<.35).sum()/8
            first.setdefault(n,[]).append((label,round(float(a),1)))
    for n,L in first.items():
        if L[-1][1]>.5:
            f=next(l for l,a in L if a>1) if any(a>1 for l,a in L) else L[-1][0]; out.setdefault(n,{})[name]=dict(from_deg=f,mm2=L[-1][1],steps=L); print(f"{n:14s} {name:22s} first at {f:>5}  area {L[-1][1]} mm2", L if len(L)<12 else L[::2])
pel=[n for n in pts if n not in yokeparts]; I=np.eye(4)
run("static",[(0,[(I,th),(I,yk)])],pel); run("static",[(0,[(I,th)])],yokeparts)
f=lambda q:[(Mp(q),th)]; r=lambda a:[(Mr(a),th),(Mr(a),yk)]
run("forward (roll 0)",[(q,f(q)+([(I,yk)] if q==0 else [])) for q in range(0,46,3)],pel); run("rearward (roll 0)",[(-q,f(-q)) for q in range(0,11,2)],pel)
run("outward",[(a,r(a)) for a in range(0,21,2)],pel); run("inward",[(-a,r(-a)) for a in range(0,6)],pel)
run("forward",[(q,f(q)) for q in range(0,46,3)],yokeparts); run("rearward",[(-q,f(-q)) for q in range(0,11,2)],yokeparts)
run("everything combined",[("all",[(Mr(a),yk) for a in np.arange(-5,20.1,2.5)]+[(Mr(a)@Mp(q),th) for a in np.arange(-5,20.1,2.5) for q in np.arange(-10,45.1,2.5)])],pel)
json.dump(dict(skin={n:round(len(q)/8) for n,q in pts.items()},cuts=out),open("cuts.json","w"),indent=1)
