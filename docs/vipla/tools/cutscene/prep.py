import json,pathlib,sys,time
import numpy as np
UB=pathlib.Path("docs/R&D/upper-body").resolve(); sys.path.insert(0,str(UB/"tools"))
import kit
from wb.kin import Mechanism
from wb.model import Model
F=UB/"whole/out"; m=Model.load(F); mech=Mechanism(m.kin); T0=mech.pose({})
print("khau:",len(T0),list(T0)[:60]); K=json.loads((F/"kinematics.json").read_text(encoding="utf-8"))
print("khop:",list(K["joints"])); print("sides:",{k:(len(v) if hasattr(v,'__len__') else v) for k,v in K["sides"].items()})
print("limits:",{k:v.get("range") for k,v in K["limits_deg"].items() if isinstance(v,dict)})
man=json.loads((F/"manifest.json").read_text(encoding="utf-8")); mid=set(K["sides"]["middle"]); D=pathlib.Path("env/cache/whole-robot/drawings/mesh")
tr={p["name"]:len(np.load(D/(p["name"]+".npz"))["t"]) for p in man["parts"]}; print("tam giac",sum(tr.values()),"lon nhat",sorted(tr.items(),key=lambda x:-x[1])[:8])
P=[]
for p in man["parts"]:
    n=p["name"]
    for sd in ("L",) if n in mid else ("L","R"):
        q=("R_" if sd=="R" else "")+n
        try: b=m.body_of(q)
        except Exception as e: b=None; print("khong co khau",q,e)
        P.append(dict(name=q,mesh=n,mirror=sd=="R",body=b))
print(len(P),"khoi"); json.dump(P,open(sys.argv[1]+"/parts.json","w"))
t=time.time(); X=mech.pose({"L.shoulder_pitch":80,"R.elbow":40,"L.knee":40,"L.hip_pitch":30}); print("giai mot tu the",round(time.time()-t,3),"s")
