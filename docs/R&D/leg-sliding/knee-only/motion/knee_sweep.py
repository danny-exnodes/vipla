"""Every pair the knee moves, complete leg, knee -3..90 in 1 deg steps, other joints at zero: contact, or gap below the wanted one. Writes the result as JSON.
    "$VIPLA_PY" knee_sweep.py knee-sweep.json"""
import sys,json; sys.path.insert(0, __file__.replace("\\", "/").rsplit("/", 1)[0])
import sim,numpy as np,itertools
from multiprocessing import Pool
def one(t):
    global L
    if "L" not in globals(): L=sim.Leg(hip_servo=False)
    T=L.mech.pose(knee=float(t))[0]; out=[]
    for a,b in PAIRS(L):
        R=np.linalg.inv(T[L.body[a]])@T[L.body[b]]
        if not L.near(a,b,R,.5): continue
        v=L.overlap(a,b,T); w=L.want(a,b)
        if v-L.base(a,b)[0]>1e-6: out.append((a,b,"touch",round(v-L.base(a,b)[0],5)))
        elif w is not None:
            g=L.gap(a,b,T,.45)
            if g<w-1e-4: out.append((a,b,"gap",round(g,3),round(w,3)))
    return t,out
def PAIRS(L):
    if not hasattr(L,"_P"):
        ex=set()
        ts=[L.mech.pose(knee=float(k))[0] for k in (0,45,90)]
        L._P=[(a,b) for a,b in itertools.combinations(sorted(L.body),2) if L.body[a]!=L.body[b] and frozenset((a,b)) not in ex and any(not np.allclose(np.linalg.inv(T[L.body[a]])@T[L.body[b]],np.eye(4),atol=1e-7) for T in ts)]
    return L._P
if __name__=="__main__":
    with Pool(9) as p: R=p.map(one,range(-3,91),chunksize=4)
    bad={}
    for t,o in R:
        for a,b,k,*g in o: bad.setdefault((a,b,k),[]).append((t,*g))
    print("angles",len(R),"pairs",len(PAIRS(sim.Leg(hip_servo=False))))
    for k,v in sorted(bad.items(),key=lambda q:q[0][2]): print(k,"from",v[0][0],"to",v[-1][0],"worst",(max if k[2]=="touch" else min)(v,key=lambda q:q[1]))
    json.dump(dict(angles=[-3,90],step=1,touching=[k[:2] for k in bad if k[2]=="touch"],nearer_than_wanted=[dict(pair=k[:2],deg=[v[0][0],v[-1][0]],gap=min(q[1] for q in v),wanted=v[0][2]) for k,v in bad.items() if k[2]=="gap"]),open(sys.argv[1],"w"),indent=1)
