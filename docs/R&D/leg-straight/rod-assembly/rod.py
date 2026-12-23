import sys, json, itertools, math
sys.path.insert(0, sys.argv[1])
import numpy as np, assemble as A, frame_lower as FL
from kit import F_foot
from concurrent.futures import ProcessPoolExecutor
M=A.load(whole=True); G={n:A.man(m) for n,m in M.items()}
K=json.load(open(sys.argv[1]+"/out/kinematics.json",encoding="utf8"))
def rot(ax,t):
    ax=np.asarray(ax,float);ax=ax/np.linalg.norm(ax);x=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]])
    return np.eye(3)+math.sin(t)*x+(1-math.cos(t))*x@x
def T(R,c0,c1): return np.c_[R, np.asarray(c1)-R@np.asarray(c0)]
def ap(g,m): return g.transform(m)
def vol(a,b):
    p,q=a.bounding_box(),b.bounding_box()
    if any(p[i]>q[i+3] or q[i]>p[i+3] for i in range(3)): return 0.
    return (a^b).volume()
ZF=F_foot[:3,0]/np.linalg.norm(F_foot[:3,0])
SH={"upper":(FL.UP,1),"lower":(FL.LO,-1)}
base=["shin_bone","ankle_servo_lower","screw_ear","ankle_servo_upper","servo_clamp_top"]+[f"screw_clamp_{i}" for i in range(1,7)]+["servo_clamp_mid"]
def rodpose(n,a,b,phi):
    r=K["rods"]["ankle_rod_"+n];a0,b0=np.array(r["ball_on_horn"]),np.array(r["ball_on_foot"])
    d0=(b0-a0)/np.linalg.norm(b0-a0);d1=(b-a)/np.linalg.norm(b-a)
    c=np.cross(d0,d1);s=np.linalg.norm(c);R=np.eye(3) if s<1e-9 else rot(c,math.atan2(s,d0@d1))
    return T(rot(d1,phi)@R,a0,a)
def total(g,n,rest,free=()):
    w=[(vol(g,G[o])-vol(G[n],G[o]),o) for o in rest if o not in free]
    return max(w) if w else (0,'')
# 1: horn end. rod snapped on horn on the bench; the pair goes onto the servo shaft, rod leaning about its ball
def horn(n):
    s,_=SH[n];j=K["joints"][f"ankle_servo_{n}_shaft"];ax=np.array(j["axis"]);r=K["rods"]["ankle_rod_"+n];a0,b0=np.array(r["ball_on_horn"]),np.array(r["ball_on_foot"])
    out=s.F[:3,:3]@np.array([0,0,1.]);out/=np.linalg.norm(out)
    H,SC=f"ankle_horn_{n}",f"screw_horn_{n}"
    rest=base+([] if n=="upper" else [])
    if n=="lower": rest=[x for x in rest if x!="servo_clamp_mid" and x not in ("screw_clamp_3","screw_clamp_4","screw_clamp_5","screw_clamp_6")]
    else: rest+=["ankle_horn_lower","screw_horn_lower","ankle_rod_lower"]
    best=None
    side=np.cross(out,(b0-a0)/np.linalg.norm(b0-a0))
    for t1 in (0,2,4,6,9,12):            # rod leans outwards
      for t2 in (0,-5,5,-10,10):
        R=rot(side,math.radians(t1))
        if out@(R@(b0-a0))<out@(b0-a0)-1e-6: R=rot(side,-math.radians(t1))
        R=rot(out,math.radians(t2))@R; g=ap(G["ankle_rod_"+n],T(R,a0,a0))
        own=max(vol(g,G[H])-vol(G["ankle_rod_"+n],G[H]),vol(g,G[SC]))
        w=(0,'',0)
        for d in np.r_[np.arange(0,4,.25),np.arange(4,40,.5)]:
            v,o=total(g.translate((out*d).tolist()),"ankle_rod_"+n,rest)
            hv=max((vol(G[H].translate((out*d).tolist()),G[o2])-vol(G[H],G[o2]),"HORN "+o2) for o2 in rest)
            w=max(w,(round(v,3),o,float(d)),(round(hv,3),hv and '' or '',float(d)) if False else (round(hv[0],3),hv[1],float(d)))
        # swing back to the working pose
        for q in np.linspace(0,1,9):
            Rq=rot(out,math.radians(t2*q))@rot(side,math.radians(t1*q)*(1 if out@(rot(side,.01)@(b0-a0))>=out@(b0-a0) else -1))
            v,o=total(ap(G["ankle_rod_"+n],T(Rq,a0,a0)),"ankle_rod_"+n,rest); w=max(w,(round(v,3),o,-1-float(q)))
        c=(w[0],round(own,3),t1,t2,w[1],w[2])
        best=c if best is None or max(c[0],c[1])<max(best[0],best[1]) else best
    return n,best
# 2: foot end. ankle unit held 'z' mm low, horn turned so the rod reaches, snap sideways there, then lift
unit=["ankle_cross","foot_riser","ankle_pin_roll","ball_stud_up","ball_stud_lo","ankle_column","ankle_rear_plate"]
def foot(a):
    n,z,ph=a
    s,sg=SH[n];r=K["rods"]["ankle_rod_"+n];a0,b0=np.array(r["ball_on_horn"]),np.array(r["ball_on_foot"]);L=np.linalg.norm(b0-a0)
    j=K["joints"][f"ankle_servo_{n}_shaft"];c,ax=np.array(j["point"]),np.array(j["axis"]); stud="ball_stud_up" if n=="upper" else "ball_stud_lo"
    H=f"ankle_horn_{n}"; stat=base+["ankle_horn_lower","ankle_horn_upper","screw_horn_lower","screw_horn_upper","shin_shell","calf_strip","ankle_core"]
    stat=[x for x in stat if x!=H]
    def solve(b,h0):
        best=None
        hs=np.radians(np.arange(-120,121,.5)); f=[np.linalg.norm(c+rot(ax,h)@(a0-c)-b)-L for h in hs]
        for i in range(len(hs)-1):
            if f[i]*f[i+1]<=0:
                h=hs[i]-f[i]*(hs[i+1]-hs[i])/(f[i+1]-f[i]+1e-15)
                if best is None or abs(h-h0)<abs(best-h0): best=h
        return best
    w=(0,'','');h=0
    def tst(zz,off,phase):
        nonlocal w,h
        d=np.array([0,0,-zz]);b=b0+d+ZF*sg*off; hh=solve(b,h)
        if hh is None: return False
        h=hh;a1=c+rot(ax,h)@(a0-c); g=ap(G["ankle_rod_"+n],rodpose(n,a1,b,math.radians(ph)*min(1,off/1.5) ))
        v=total(g,"ankle_rod_"+n,stat); w=max(w,(round(v[0],3),v[1],f"{phase} z{zz:.1f} off{off:.1f}"))
        hg=ap(G[H],T(rot(ax,h),c,c)); q=max((vol(hg,G[o])-vol(G[H],G[o]),"HORN "+o) for o in stat); w=max(w,(round(q[0],3),q[1],f"{phase} z{zz:.1f}"))
        for u in unit:
            if u==stud and off<1.6: continue
            uv=vol(g,G[u].translate(d.tolist()))-vol(G["ankle_rod_"+n],G[u]); w=max(w,(round(uv,3),u,f"{phase} z{zz:.1f} off{off:.1f}"))
        return True
    for zz in np.arange(0,z+.01,.5):
        if not tst(zz,0,"lift"): return n,z,ph,None
    for off in np.arange(0,2.61,.2):
        if not tst(z,off,"snap"): return n,z,ph,None
    return n,z,ph,round(math.degrees(h),1),w
if __name__=="__main__":
    with ProcessPoolExecutor(8) as ex:
        for q in ex.map(horn,["upper","lower"]): print("horn end (overlap, with own horn, lean, swing, partner, at)",q,flush=True)
        res=list(ex.map(foot,[(n,z,p) for n in SH for z in (0,2,4,6,8,10,12) for p in (0,)]))
        for r in res: print(r)
