import json,glob,os,re,numpy as np,trimesh
F="docs/vipla/frames/VPII/"; A="docs/vipla/armors/Tusker/vpii/assembly/"
J=json.load(open(F+"joints.json",encoding="utf-8"))["joints"]
links={os.path.basename(p)[:-4]:trimesh.load(p) for p in glob.glob(F+"links/*.stl")}
arm=[ (os.path.basename(p)[:-4],trimesh.load(p)) for p in glob.glob(A+"*.stl")]
RHO=1.15e-3 # g/mm3
pts={k:[] for k in links}
for k,m in links.items(): pts[k].append((abs(m.volume)*RHO,m.center_mass))
un=[]
for n,m in arm:
    c=[k for k in links if n==k or n.startswith(k+"_")]
    if c: pts[max(c,key=len)].append((abs(m.volume)*RHO,m.center_mass))
    else: un.append(n)
S={"STS3032":20.,"SCS0009":13.}
for j in J:
    if j.get("servo"):
        c=j.get("servo_center") or j["pivot"]; h=j["parent"]
        if h in pts: pts[h].append((S[j["servo"]],np.array(c)))
ch={}
for j in J:
    if j["child"] in links: ch.setdefault(j["parent"],[]).append(j["child"])
def sub(k):
    o=[k]
    for c in ch.get(k,[]): o+=sub(c)
    return o
print("không gán:",un); tot=sum(m for v in pts.values() for m,_ in v); print("tổng g",round(tot))
b=links["thigh_R"].bounds; print("thigh",b.round(1).tolist())
c=trimesh.load(F+"concept.stl")
for z,n in((144.5,"gối"),(165,"trên gối"),(185,"giữa đùi"),(205,"đùi trên"),(125,"dưới gối"),(100,"bắp chân"),(42.5,"cổ chân"),(327.5,"khuỷu"),(350,"bắp tay"),(300,"cẳng tay")):
    s=c.section(plane_origin=[0,0,z],plane_normal=[0,0,1]); 
    best=None
    for d in s.discrete:
        if d[:,0].min()>12:
            q=d; w=(np.ptp(q[:,0]),np.ptp(q[:,1]),q[:,0].mean(),q[:,1].min(),q[:,1].max())
            if best is None or w[0]*w[1]>best[0]*best[1]: best=w
    print(n,z,"rộng/sâu/xc/ymin/ymax",np.round(best,1) if best else None)
g=9.81e-6
for j in J:
    if j["name"].endswith("_L") or j["child"] not in links: continue
    ks=sub(j["child"]); P=np.array(j["pivot"]); ax=np.array(j["axis"]);ax=ax/np.linalg.norm(ax)
    M=sum(m for k in ks for m,_ in pts[k]); C=sum(m*np.array(x) for k in ks for m,x in pts[k])/M
    r=C-P; r=r-r.dot(ax)*ax
    print(f"{j['name']:14s} khối lượng sau khớp {M:6.0f} g  tay đòn {np.linalg.norm(r):5.1f} mm  mô-men xấu nhất {M*np.linalg.norm(r)*g:.3f} N·m = {M*np.linalg.norm(r)/1e4:.2f} kg·cm")
