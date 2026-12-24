from lib import *
import link
LL=22.
MIR=np.diag([-1.,1,1,1])
H0=frame(P0,U,[0,0,1])                      # hip frame: X outer, Y REAR, Z up
def cyl(p,d,t0,t1,r):                        # world cylinder
    d=np.asarray(d,float);d/=np.linalg.norm(d)
    return T(cylx(r,t0,t1),frame(p,d,[0,0,1] if abs(d[2])<.9 else [0,1,0]))
def bar(p,q,d,w,t0,t1):                      # link plate from p to q, thickness along d
    d=np.asarray(d,float);p=np.asarray(p,float);q=np.asarray(q,float)
    return mf.Manifold.batch_hull([cyl(p,d,t0,t1,w/2),cyl(q,d,t0,t1,w/2)])
D0=dict(ax=(0.,0.),Sp=(-14.,0.),Rp=9.,ap=90,bp=80, xr=-36.,zr=259.,Sr=(19.,13.),Rr=9.,ar=350,br=320, yh=16., rcr=6.)
class Hip:
    def __init__(s,**k):
        s.k=k={**D0,**k}; f,z=k["ax"]; s.fl=k.get("flip",0)
        H=H0.copy(); H[:3,3]=(H0@[0,-f,z,1])[:3]; s.H=H; s.pp=H[:3,3]; s.pr=np.array([k["xr"],0,k["zr"]])
        loc=lambda X,f,z:(H@[X,-f,z,1])[:3]; s.loc=loc
        F=H[:3,:3]@np.array([0,-1,0]);Zz=H[:3,2]; s.F,s.Z=F,Zz
        # pitch servo: horn face X=-12.7 ; long end down (sign -1) or up
        XH=-12.7; ld=k.get("longp",-1)
        s.ps,_=servo(loc(XH,*k["Sp"]),U,Zz*ld)
        tube=T(cylx(6,-36,-13.2),H); 
        yk=tube
        lug=cyl([k["xr"],0,k["zr"]],[0,1,0],k["yh"]-LL,k["yh"],6)
        # web between lug and tube, servo saddle plate (inner end + top)
        a=mf.Manifold.batch_hull([T(cylx(5,-28,-18),H),cyl([k["xr"],0,k["zr"]],[0,1,0],k["yh"]-9,k["yh"]-1,5)])
        # roll arm
        b=math.radians(k["br"]);rb=np.array([k["Rr"]*math.cos(b),0,k["Rr"]*math.sin(b)])
        s.rpin=s.pr+rb
        arm=bar(s.pr,s.rpin,[0,1,0],5.5,*((k["yh"]-3,k["yh"]) if not s.fl else (k["yh"]-LL,k["yh"]-LL+3)))
        s.yoke={"pitch_servo":s.ps,"yoke_tube":yk,"yoke_lug":lug,"yoke_web":a,"yoke_rollarm":arm}
        # thigh new parts
        b=math.radians(k["bp"]);s.tpin=(k["Rp"]*math.cos(b),k["Rp"]*math.sin(b))
        ch=mf.Manifold.batch_hull([T(cylx(5,-39.5,-36.5),H),T(box((-39.5,-5,-23),(-36.5,5,-20)),H)])
        plug=bar(loc(-9.7,0,0),loc(-9.7,*s.tpin),U,6,0,3)
        s.thnew={"inner_cheek":ch,"arm_lug":plug,"pitch_shaft":T(cylx(2,-40,-6.7),H)}
        # pelvis
        y=k["yh"]
        s.Srw=s.pr+np.array([k["Sr"][0],0,k["Sr"][1]])
        s.rs,_=servo(s.Srw+[0,y,0],[0,1,0],[-1,0,0]) if not s.fl else servo(s.Srw+[0,y-LL,0],[0,-1,0],[-1,0,0])
        c=lambda y0,y1:mf.Manifold.batch_hull([cyl(s.pr,[0,1,0],y0,y1,4.5),cyl(s.pr+[14,0,10],[0,1,0],y0,y1,4.5)])
        g0,g1=(y+3.3,y+6.3) if not s.fl else (y+.3,y+3.3)
        h0,h1=(y-LL-3.3,y-LL-.3) if not s.fl else (y-LL-6.3,y-LL-3.3)
        s.pel={"roll_servo":s.rs,"cheek_front":cyl(s.pr,[0,1,0],g0,g1,4.5),"cheek_rear":cyl(s.pr,[0,1,0],h0,h1,4.5),"roll_shaft":cyl(s.pr,[0,1,0],h0,g1,2)}
        ws,_=servo([0,7.58,289.5+4.0*0],[0,0,1],[0,k.get("wl",1),0]); s.pel["waist_servo"]=ws
        s.pel["stand_tube"]=box((-6.5,-29,k.get("zst",250)-6.5),(6.5,k.get("yst",0),k.get("zst",250)+6.5))
    def Mr(s,r): return rollM(s.pr,r)
    def Mp(s,p): return pitchM(s.pp,p)
    def plink(s,p):  # link of the pitch drive in yoke coordinates + crank end
        k=s.k;L,t=link.solve(k["Sp"],6,k["ap"],k["Rp"],k["bp"],np.array([0.,p])); al=math.radians(k["ap"]+t[1,0]);be=math.radians(k["bp"]+p)
        A=(k["Sp"][0]+6*math.cos(al),k["Sp"][1]+6*math.sin(al));Bq=(k["Rp"]*math.cos(be),k["Rp"]*math.sin(be))
        return bar(s.loc(-10,*A),s.loc(-10,*Bq),U,4.4,-2.4,0)
    def rlink(s,r):
        k=s.k;L,t=link.solve(k["Sr"],6,k["ar"],k["Rr"],k["br"],np.array([0.,rsgn*r])); al=math.radians(k["ar"]+t[1,0]);be=math.radians(k["br"]+rsgn*r)
        A=s.pr+[k["Sr"][0]+6*math.cos(al),k["yh"],k["Sr"][1]+6*math.sin(al)];Bq=s.pr+[k["Rr"]*math.cos(be),k["yh"],k["Rr"]*math.sin(be)]
        return bar(A,Bq,[0,1,0],4.4,.3,2.7) if not s.fl else bar(A-[0,LL,0],Bq-[0,LL,0],[0,1,0],4.4,-2.7,-.3)
# sign: outward roll in the (x,z) plane; left leg bottom goes to -x: (0,-1)->(-s,-c): that is clockwise => angle decreases
rsgn=-1
THP=[p for b in("thigh","servo_knee") for p in K["bodies"][b]["parts"] if not p.startswith("screw")]
_c={}
def th(p):
    if p not in _c: _c[p]=man(stl(B+"stl/"+p+".stl"))
    return _c[p]
