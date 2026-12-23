import sys; sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight/motion")
import sim, numpy as np, json, pathlib, manifold3d as mf
G=pathlib.Path(__file__).parent; L=sim.Leg(G/"geo"); M=L.mech
sim.CAP["ankle_roll"]=175; print("roll outward uncapped",M.limit("ankle_roll",1)); sim.CAP["ankle_roll"]=90
for j,d in (("knee",1),("knee",-1),("ankle_pitch",1),("ankle_pitch",-1),("ankle_roll",1),("ankle_roll",-1)):
    e=M.limit(j,d)[0]
    for f in (0,.25,.5,.75,.97):
        I=M.pose(**{j:e*f})[1]; print(j,round(e*f,1),{k:round(v,1) for k,v in I["horn"].items() if v},{k:round(v,2) for k,v in I["leverage"].items()},{k:np.round(v,0).tolist() for k,v in I["cup_tilt"].items()})
# hip: does the moving left leg reach the mirrored straight right leg / the middle plane x=0
V=[(n,np.asarray(L.g(n)[0].to_mesh().vert_properties)[:,:3]) for n in L.body if n!="assumed_hip_servo"]
print("straight max x",max((v[:,0].max(),n) for n,v in V))
near=[n for n,v in V if v[:,0].max()>-25]
for h in (*range(-60,131,10),):
    T=M.pose(hip=h)[0]; q=max((round(float(sim.ap(T[L.body[n]],v)[:,0].max()),1),n) for n,v in V); print(h,q,end="; ")
print()
Rm=[(n,L.g(n)[0].mirror([1,0,0])) for n,_ in V]
print("right leg mirrored straight vs left hip angle: overlap")
for sgn in (1,-1):
  for h in np.arange(0,131,2.0):
    T=M.pose(hip=sgn*h)[0]; hit=[]
    for n,v in V:
        m=L.g(n)[0].transform(T[L.body[n]][:3]); bb=m.bounding_box()
        for k,r in Rm:
            rb=r.bounding_box()
            if all(bb[i]<rb[i+3] and rb[i]<bb[i+3] for i in range(3)):
                x=(m^r).volume()
                if x>1e-6: hit.append((round(x,2),n,k))
    if hit: print("touch at",sgn*h,sorted(hit)[-3:]); break
  else: print("none to",sgn*130)
