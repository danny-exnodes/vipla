# sensitivity of the ankle limits to the assumed free spin of the rods; and independent check of simple contacts
import sys, json, math, pathlib, numpy as np
G=pathlib.Path(__file__).parent
sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight/motion")
import sim
base=sim.Mechanism.rod
def make(w):
    def rod(s,c,horn,end):
        M,t=base(s,c,horn,end)
        p,q=sim.ap(horn,c.pin),sim.ap(end,c.end); u=(q-p)/np.linalg.norm(q-p)
        psi=[]
        for d,T in ((c.d,horn),(s.stud_foot,end)):
            cup,stud=M[:3,:3]@d,T[:3,:3]@d
            a,b=(v-u*(v@u) for v in (cup,stud)); psi.append(math.degrees(math.atan2(np.cross(a,b)@u,a@b)))
        # M already at the mean; psi = +-delta. w=0 -> cup square to horn stud, 1 -> square to foot stud
        R=sim.rot(np.zeros(3),u,psi[0]*(1-w)+psi[1]*w)
        N=np.eye(4); N[:3,:3]=R[:3,:3]@M[:3,:3]; N[:3,3]=p-N[:3,:3]@c.pin
        return N,t
    return rod
out={}
for w in (0,0.5,1):
    sim.Mechanism.rod=make(w)
    for j,d in (("ankle_pitch","toe_up"),("ankle_pitch","toe_down"),("ankle_roll","outward"),("ankle_roll","inward")):
        L=sim.Leg(G/"geo",hip_servo=False)
        r=L.free_range(j,d,parts="frame",jobs=1)
        out[f"{j} {d} w={w}"]=[(r[k]["angle"],r[k]["a"],r[k]["b"]) for k in ("touch","clear")]
        print(j,d,w,out[f"{j} {d} w={w}"],flush=True)
json.dump(out,open(G/"spin.json","w"),indent=1)
