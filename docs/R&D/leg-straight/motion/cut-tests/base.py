import sys; sys.path.insert(0,str(__import__("pathlib").Path(__file__).parent)); sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight/motion")
from vis import *; import sim, time
kin=json.load(open(G/"geo/kinematics.json")); Vw=views(kin)
names=sorted(n for b in kin["bodies"].values() for n in b["parts"]); (G/"buf").mkdir(exist_ok=True); json.dump(names,open(G/"buf/names.json","w"))
P=[sim.read_stl(G/f"geo/stl/{n}.stl") for n in names]; P=[(v.astype(float),t.astype(np.int32)) for v,t in P]
from concurrent.futures import ThreadPoolExecutor
def one(k):
    M,w,h,mm=Vw[k]; z1=np.zeros((h,w)); z2=np.zeros((h,w)); i1=np.full((h,w),-1,np.int16)
    for n,(v,t) in enumerate(P):
        _,z=raster(v,t,M,0,0,w,h)
        f=z>z1; z2=np.where(f,z1,np.maximum(z2,z)); i1[f]=n; z1=np.where(f,z,z1)
    s=k.replace(" ","_"); np.save(G/f"buf/{s}_z1.npy",z1); np.save(G/f"buf/{s}_z2.npy",z2); np.save(G/f"buf/{s}_i1.npy",i1); return k,int((i1>=0).sum()),mm
t=time.time()
with ThreadPoolExecutor(8) as e:
    for r in e.map(one,Vw): print(*r)
print(time.time()-t)
