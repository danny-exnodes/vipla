"""buttock_shell and buttock_rim of ../../out against all neighbours, both sides, with control poses that must collide"""
import sys;sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build")
import numpy as np, trimesh, pathlib, time, json
import module, interface_check as IC
from frame_pelvis import *
IC.setup(); S=IC.S; N=("buttock_shell","buttock_rim"); t0=time.time()
R=.3; W={}; cnt={}
def t(tag,A,B,pose,skip=()):
    out=[]; c=IC.cross(A,B,tag,out,reach=R,skip=lambda a,b:(a,b) in skip); cnt[tag]=cnt.get(tag,0)+c; cnt[tag+" parts"]=len(B)
    for k,a,b,v,d in out:
        q=W.setdefault((k,a,b),[0,9,None,0]); q[3]+=1
        if (v,-d)>(q[0],-q[1]): q[0],q[1],q[2]=v,d,pose
X={n:S[n] for n in N}; far=lambda D:D
print("shell x rim seat overlap", round((X[N[0]]^X[N[1]]).volume(),3))
for r in np.arange(-5,20.1,1.25):
    pel,yo,fl=IC.hip(0,r); A={n:yo.pop(n) for n in N}
    P=IC.fixed(pel,drop=("stand_plug",)); P["stand_plug"]=S["stand_plug"]
    P["stand_tube"]=S["stand_tube"]
    t("pelvis+stand",A,P,("roll",r))
    if r==0: t("own yoke parts",A,yo,"fixed")
for p in np.arange(-10,45.1,1.25):
    pel,yo,fl=IC.hip(p,0); t("own flange+links",{n:yo[n] for n in N},{**fl,**{n:yo[n] for n in("pitch_horn","pitch_link","pitch_crank_pin")}},("pitch",p))
    for k in ((0,90) if p%5==0 else (0,)): t("own leg",{n:S[n] for n in N},IC.leg(p,0,k),("pitch",p,"knee",k))
for rl in (-5,-2.5,0,5,10,20):
    _,yl,_=IC.hip(0,rl); A={n:yl[n] for n in N}
    for rr in (-5,0,20):
        for p in (-10,0,10,20,30,45):
            _,yr,fr=IC.hip(p,rr); t("other side",A,IC.mirr({**yr,**fr,**IC.leg(p,rr)}),("roll",rl,"other roll",rr,"other pitch",p))
print("tests",cnt)
for k,q in sorted(W.items(),key=lambda k:(-k[1][0],k[1][1])): print("  ",k,"mm3",q[0],"gap",q[1],"at",q[2],"poses",q[3])
# control: must collide
out=[];_,y,_=IC.hip(0,-12);IC.cross({n:y[n] for n in N},{**IC.fixed(IC.hip(0,0)[0]),"stand_tube":S["stand_tube"]},"control roll -12",out);IC.cross({n:y[n] for n in N},IC.mirr({n:y[n] for n in N}),"control other shell -12",out)
IC.cross({n:S[n] for n in N},IC.leg(-20,0),"control pitch -20",out);print("CONTROL",[(o[0],o[1],o[2],o[3]) for o in out]);print(round(time.time()-t0),"s")
