"""exact check: print armour (both sides) against thigh / yoke / pelvis solids over the range; and armour against armour; assembly studs excluded nothing"""
import sys,pickle,json,time;sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build")
import kit,numpy as np,manifold3d as mf
import frame_pelvis as fp
O="D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/out-armour/"; F=pickle.load(open("frame.pkl","rb"))
def man(v,f):
    q=mf.Manifold(mf.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32))); return q if q.volume()>0 else mf.Manifold(mf.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32)[:,::-1].copy()))
A={n:(m.link,man(m.v,m.t)) for n,m in kit.load(O+"print").items()}; mir=lambda q:q.mirror((1,0,0))
LEG=["thigh_shell_outer","thigh_shell_inner","thigh_carbon_front","thigh_carbon_rear","thigh_gap","thigh_slot","hip_strut","knee_servo","thigh_gold"]
S=kit.load("D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build/out/stl")
B={"thigh":{n:man(S[n].v,S[n].t) for n in LEG}}
for n,(b,v,f) in F.items():
    if b in("yoke_way","pel_way") or n=="stand_tube": continue
    B.setdefault({"flange":"thigh","pitch_horn":"yokemoving","pitch_link":"yokemoving","roll_horn":"pelvis","roll_link":"rl"}.get(b,b),{})[n]=man(v,f)
T=lambda q,M:q.transform(np.asarray(M)[:3])
print({k:len(v) for k,v in B.items()}); bad={}
def hit(a,b,qa,qb,pose):
    x,y=qa.bounding_box(),qb.bounding_box()
    if any(x[i]>y[i+3] or y[i]>x[i+3] for i in range(3)): return
    v=(qa^qb).volume()
    if v>.02:
        k=(a,b); o=bad.setdefault(k,[0,None,0]); o[2]+=1
        if v>o[0]: o[0],o[1]=round(v,2),pose
pel={n:q for n,(l,q) in A.items() if l=="pelvis"}; yk={n:q for n,(l,q) in A.items() if l=="yoke"}
cen=("crotch_plate","front_cover","rear_plate","stand_plug")
# static neighbours
N=list(A)
for i,a in enumerate(N):
    for b in N[i+1:]:
        hit("static "+a,b,A[a][1],A[b][1],0)
    if a not in cen: hit("static "+a,a+" mirror",A[a][1],mir(A[a][1]),0)
    for b in B["pelvis"]:
        if A[a][0]=="pelvis": hit("fixed "+a,b,A[a][1],B["pelvis"][b],0)
    if A[a][0]=="yoke":
        for b in B["yoke"]: hit("fixed "+a,b,A[a][1],B["yoke"][b],0)
P_=np.arange(-10,45.1,2.5) if len(sys.argv)<2 else np.arange(-10,45.1,5); R_=np.arange(-5,20.1,2.5)
for p in P_:
    for a,q in yk.items():
        for b,t in B["thigh"].items(): hit(a,b,q,T(t,fp.Mp(p)),(p,"-"))
        hit(a,"pitch_link",q,fp.p_link(p),(p,"-"))
for r in R_:
    M=fp.Mr(r); rl=fp.r_link(r)
    for a,q in pel.items():
        hit(a,"roll_link",q,rl,("-",r))
        for b,t in {**B["yoke"],**yk}.items(): hit(a,b,q,T(t,M),("-",r))
    for b,t in yk.items():
        for c,u in B["pelvis"].items(): hit(b,c,T(t,M),u,("-",r))
        hit(b,"roll_link",T(t,M),rl,("-",r)); hit(b,"other side "+b,T(t,M),mir(T(t,M)),("-",r))
    for p in P_:
        MM=M@fp.Mp(p)
        for b,t in B["thigh"].items():
            q=T(t,MM)
            for a,u in pel.items(): hit(a,b,u,q,(float(p),float(r)))
print("contacts",len(bad))
for k,v in sorted(bad.items(),key=lambda k:-k[1][0]): print("  ",k,"max mm3",v[0],"at",v[1],"poses",v[2])
json.dump([dict(a=k[0],b=k[1],mm3=v[0],pose=str(v[1]),poses=v[2]) for k,v in bad.items()],open("chk.json","w"),indent=1)
