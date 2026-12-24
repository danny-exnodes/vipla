import numpy as np, sys
d=np.load("depth.npz"); th,z=d["th"],d["z"]
L=["fixed","ankle","knee","thigh"]
D=np.stack([d[l+"_d"] for l in L]); k=D.argmin(0); m=D.min(0)
who=np.stack([d[l+"_who"] for l in L]); pose=np.stack([d[l+"_pose"] for l in L])
def tab(t0,t1,z0,z1,st=6,sz=4):
    print("depth to frame, min in cell; col theta, row z"); T=np.arange(t0,t1+.1,st); print("  z   "+" ".join(f"{t:5.0f}" for t in T))
    for q in np.arange(z1,z0-.1,-sz):
        r=[]
        for t in T:
            i=np.abs((th-t+180)%360-180)<=st/2; j=np.abs(z-q)<=sz/2
            v=m[np.ix_(i,j)].min(); r.append(f"{v:5.1f}" if v<90 else "   --")
        print(f"{q:5.0f} "+" ".join(r))
def low(name,t0,t1,z0,z1):
    i=(((th-t0)%360)<=(t1-t0)); j=(z>=z0)&(z<=z1); s=np.ix_(i,j); a=m[s]; print(name, "min",round(a.min(),2),"5%",round(np.percentile(a,5),2),"median",round(np.median(a),2))
    seen={}
    for q in np.argsort(a.ravel()):
        u,v=np.unravel_index(q,a.shape); l=k[s][u,v]; w=who[l][s][u,v]
        if w and w not in seen and a[u,v]<5: seen[w]=(round(a[u,v],2),int(th[i][u]),int(z[j][v]),pose[l][s][u,v])
    print("    ",dict(list(seen.items())[:8]))
print("front"); tab(18,168,-110,-34,10,4); print("rear"); tab(-114,-48,-102,-14,6,4)
low("front plate zone",24,162,-104,-50); low("front carbon",70,110,-50,-37); low("calf strip zone",-103,-55,-99,-36); low("rear carbon",-88,-64,-36,-19)
for l in ("collar","cups"):
    a=d[l+"_d"]; i=np.where(a<90); print(l,"min depth",a.min().round(2),"theta/z of <2.2:",sorted({(int(th[u]),int(z[v])) for u,v in zip(*i) if a[u,v]<2.2})[:40])
