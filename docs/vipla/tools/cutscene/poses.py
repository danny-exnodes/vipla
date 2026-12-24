"""Tư thế robot trong giới hạn khớp thật, hai bàn chân chạm đất phẳng. poses.py <q.json> <ra.json>"""
import json,pathlib,sys,numpy as np
from scipy.optimize import least_squares
UB=pathlib.Path("docs/R&D/upper-body").resolve(); sys.path.insert(0,str(UB/"tools"))
from wb.kin import Mechanism
from wb.model import Model
m=Model.load(UB/"whole/out"); mech=Mechanism(m.kin); T0=mech.pose({}); I0={b:np.linalg.inv(T0[b]) for b in T0}
LIM=dict(hip_pitch=(-10,45),hip_roll=(-5,20),knee=(-1,90),ankle_pitch=(-18,18),ankle_roll=(-9,9))
def giai(q,cham=True,buoc=None):
    """Chỉnh hai chân gần tư thế mong muốn nhất sao cho cả hai bàn chân nằm phẳng trên đất. buoc: bàn chân phải lệch (x,y) mm so với chỗ đứng thẳng."""
    K=[f"{s}.{j}" for s in "LR" for j in LIM]; x0=np.array([q.get(k,0.) for k in K]); lo,hi=np.array([LIM[k[2:]] for k in K]).T
    def X(x): T=mech.pose({**q,**dict(zip(K,map(float,x)))}); return {b:T[b]@I0[b] for b in T}
    def e(x):
        T=X(np.clip(x,lo,hi)); r=np.linalg.inv(T["foot"])@T["R_foot"]; f=T0["R_foot"][:3,3]; p=r[:3,:3]@f+r[:3,3]-f
        return np.r_[r[:3,2][:2]*150,p[2]*1.5,(x-x0)*.12]+0
    s=least_squares(e,np.clip(x0,lo+1e-3,hi-1e-3),bounds=(lo,hi)); T=X(s.x); r=np.linalg.inv(T["foot"])@T["R_foot"]; f=T0["R_foot"][:3,3]; p=r[:3,:3]@f+r[:3,3]-f
    return dict(zip(K,s.x.round(1).tolist())),T,(round(float(p[2]),2),round(float(np.degrees(np.arccos(min(1,r[2,2])))),1))
if __name__=="__main__":
    Q=json.load(open(sys.argv[1])); R={}
    for n,d in Q.items():
        k,T,er=giai(d["q"]); root=np.linalg.inv(T["foot"]); R[n]=dict(root=root.tolist(),khau={b:T[b].tolist() for b in T}); print(n,"lệch đất mm, nghiêng độ:",er,k)
    json.dump(R,open(sys.argv[2],"w"))
