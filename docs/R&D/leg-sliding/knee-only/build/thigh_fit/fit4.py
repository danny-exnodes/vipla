from fit3 import *
# crest curve in the close_R image: right border of the white shell, smoothed, extended straight down
def crest_curve():
    P=segi("close_R","thigh_shell_outer",T5,lambda P:(P[:,1]>1034)&(P[:,1]<1378)&(P[:,0]>480),step=1.0,trim=0)
    q=segi("close_R","hip_shell_u",T5,lambda P:(P[:,0]>425)&(P[:,1]<1022),step=1.0,trim=0)
    g=np.arange(q[:,1].min()+2,P[:,1].max(),2.0); x=np.full(len(g),-1e9)
    for A in(P,q):
        A=A[np.argsort(A[:,1])]; v=np.interp(g,A[:,1],A[:,0],left=-1e9,right=-1e9); x=np.maximum(x,v)
    ok=x>0; x=np.interp(g,g[ok],x[ok]); 
    y0=950.0; k=g>=y0; g,x=g[k],x[k]
    x=nd.gaussian_filter1d(x,3,mode="nearest")
    sl=(x[4]-x[0])/(g[4]-g[0])                                   # above the plate shoulder: leave the edge tangentially, bending outside it
    yy=np.arange(y0-60,y0,6.0); xx=x[0]+sl*(yy-y0)+0.012*(yy-y0)**2
    return np.r_[np.c_[xx,yy],np.c_[x,g],[[x[-1]-14,g[-1]+60],[x[-1]-40,g[-1]+160]]]
CREST=crest_curve()
def Rflank(th,z,tilt=3.0):
    """radius of the flank: ruled surface through the crest curve along the rays of close_R (turned by 'tilt' degrees away from that camera's sight)"""
    # for each z: ray of the crest pixel whose 3D height at the crest depth is z. The rays are nearly level: solve by projecting points
    th=np.asarray(th,float); z=np.asarray(z,float); lo=np.zeros(len(th))+2.0; hi=np.zeros(len(th))+90.0
    def side(r):
        P=np.c_[C0[0]+r*np.cos(th*RAD),C0[1]+r*np.sin(th*RAD),z]; q=leg_uv("close_R",P)
        return q[:,0]-np.interp(q[:,1],CREST[:,1],CREST[:,0])          # >0: right of the border = outside
    # along r the sign changes once in the range of interest (th 80..160)
    a,b=side(lo),side(hi); out=np.full(len(th),90.0)
    # outside at large depth (small r)? the ray direction is az 66: for th>66 growing r moves right in the image
    for _ in range(40):
        m=(lo+hi)/2; s=side(m); up=s>0; hi=np.where(up,m,hi); lo=np.where(up,lo,m)
    ok=(a<0)&(b>0); out[ok]=((lo+hi)/2)[ok]; out[(a>0)]=2.0
    return out
def Rcomp(c,k=2.0):
    def f(th,z):
        th=(np.asarray(th,float)+180)%360-180; z=np.asarray(z,float); a=val(c,th,z)[0]; use=(th>45)&(th<175)&(z>10)&(z<119); b=np.full(len(th),99.0)
        if use.any(): b[use]=Rflank(th[use],z[use])
        b=np.where(use,b,99.0); return np.minimum(a,b)-np.maximum(k-np.abs(a-b),0)**2/k*.25
    return f
def lift_f(fn,v,px,off=0.0):
    o,d=leg_rays(v,px); t0=-(o[:2]-C0)@d[:,:2].T/(d[:,:2]**2).sum(1); t=t0[:,None]+TT[None]; P=(o+d[:,None,:]*t[...,None]); sh=t.shape; Q=P.reshape(-1,3)
    th,r=polar_of(Q); f=(r-fn(th,Q[:,2])-off).reshape(sh); hit=(f[:,1:]<=0)&(f[:,:-1]>0); has=hit.any(1); k=hit.argmax(1); m=np.arange(len(d)); a,b=f[m,k],f[m,k+1]
    return P[m,k]+d*(np.where(has,a/np.where(a==b,1,a-b),0)*.5)[:,None],has
def rows_to(th,z,R,wt):
    def f(c):
        a=val(c,th,z); return a[3],a[4],a[0]-R,np.full(len(th),wt)
    return f
def face(ci=None,c=None,top=.4,lt=.35,rim=.3,sup=.4,scr=.8,it=40,e=0.0,wring=.6,wtop=.3,wback=1.5,wlip=.7,rear=.5,l3=0.0):
    L=[t for t in outer_data(top,0.0) if t[4]!="crest"]; outer_stereo()
    L=[t for t in L if not (t[0]=="side2" and t[1][:,0].min()>640 and t[1][:,1].max()<740)]
    out=[]
    for v,P,o,w,n in L:
        if v=="side2" and n=="thigh_shell_outer":
            if P[:,0].max()<510: w*=sup if P[:,1].max()<746 else 1
            else: P=P[~((P[:,0]>600)&(P[:,1]>868))]
        if v.startswith("back") and n=="hip_shell_u": w*=wback
        out.append((v,P,o,w,n))
    P=segi("side2","thigh_carbon_front",["IGN"],lambda P:(P[:,1]<668)&(P[:,0]<592)&(P[:,0]>500)); out.append(("side2",P,RIMO,rim,"rim"))
    sv.SIL[:]=out; sv.RNG.clear(); sv.RNG.update({"hip_shell_u":(-120,104),"thigh_shell_outer":(-120,104),"rim":(10,95)})
    for i,t in enumerate(sv.ST):
        if t[-1] in("topplate","grooveF"): sv.ST[i]=(*t[:6],t[6]*wtop,t[7])
    for v in("back_L","back_R"):
        a=segi(v,"thigh_shell_outer",["thigh_carbon_front","thigh_carbon_rear"],lambda P:(P[:,1]>625)&(P[:,1]<760)); b=segi("side2","thigh_shell_outer",T5,lambda P:(P[:,0]>640)&(P[:,1]<735),step=.5); sv.ST.append((v,a,0.,"side2",b,0.,wlip,"rearlip"))
        a=segi(v,"thigh_shell_outer",["knee_arch"]); b=segi("side2","thigh_shell_outer",["bg"],lambda P:(P[:,0]>620)&(P[:,1]>850),step=.5); sv.ST.append((v,a,0.,"side2",b,0.,wlip,"reararch"))
    ex=[ring_rows(e,wt=wring)]
    # crest: border in close_R and front outline in side2 meet in one 3D curve
    sf=np.concatenate([segi("side2","thigh_shell_outer",["IGN"],lambda P:(P[:,0]<505)&(P[:,1]<745),step=.5,trim=0),segi("side2","thigh_shell_outer",["bg"],lambda P:P[:,0]<510,step=.5,trim=0)]); sf=sf[np.argsort(sf[:,1])]
    cr=CREST[(CREST[:,1]>1040)&(CREST[:,1]<1376)][::3]; X=[]
    o,d=leg_rays("close_R",cr)
    for p,dd in zip(cr,d):
        t0=-((o[:2]-C0)@dd[:2])/(dd[:2]@dd[:2]); Q=o+dd*(t0+np.arange(-60,10,.2))[:,None]; q=leg_uv("side2",Q); g=q[:,0]-np.interp(q[:,1],sf[:,1],sf[:,0]); k=np.nonzero(np.diff(np.sign(g)))[0]
        if len(k): X.append(Q[k[0]])
    X=np.array(X); th,r=polar_of(X); global CR3; CR3=X
    for a,b,w in ((0,80,scr),(80,88,scr*sup),(88,200,scr*sup*.4)):
        k=(X[:,2]>=a)&(X[:,2]<b)
        if k.any(): ex.append(rows_to(th[k],X[k,2],r[k]+.7,w*.8))
    if ci is not None: ex+=[tie_rows(grid(-150,-85,-6,96),ci,rear),tie_rows(grid(140,205,-6,120),ci,.03,-8)]
    return solve(it=it,lt=lt,lz=lt,ltz=lt*.8,l3=l3,verbose=False,extra=ex,c=None if c is None else c.copy())
def fdist(c,P):
    """signed distance to the face"""
    th,r=polar_of(P); R,Rt,Rz,_,_=val(c,th,P[:,2]); return (r-R)/np.sqrt(1+(Rt/R)**2+Rz**2)
def depth_curve(co,taper=(86,111),end=2.4):
    """depth of the foot below the face over z: measured from the left-leg view up to taper[0], then running out"""
    fn=Rcomp(co); X,h=lift_f(fn,"close_L",segi("close_L","thigh_shell_outer",T5,lambda P:P[:,1]<1390)); X=X[h]; X=X[np.argsort(X[:,2])]; d=-fdist(co,X); z=X[:,2]
    zz=np.arange(20,126,2.0); k=(z>26)&(z<taper[0]); v=np.interp(zz,z[k],nd.gaussian_filter1d(d[k],4,mode="nearest"))
    top=v[np.abs(zz-taper[0]).argmin()]; t=np.clip((zz-taper[0])/(taper[1]-taper[0]),0,1); t=t*t*(3-2*t)
    v=np.where(zz>=taper[0],top+(end-top)*t,v); v=np.where(zz<27,v[np.abs(zz-28).argmin()],v)
    return zz,nd.gaussian_filter1d(v,1.2,mode="nearest"),X,d
def feet(co,DD):
    """3D foot line: along the sight ray of close_R behind the crest, where the face is DD(z) mm above"""
    cr=CREST[(CREST[:,1]>951)&(CREST[:,1]<1376)][::4]; o,d=leg_rays("close_R",cr); out=[]
    for dd in d:
        t0=-((o[:2]-C0)@dd[:2])/(dd[:2]@dd[:2]); Q=o+dd*(t0+np.arange(-60,5,.1))[:,None]; f=fdist(co,Q)+np.interp(Q[:,2],*DD); k=np.nonzero((f[:-1]>0)&(f[1:]<=0))[0]
        if len(k): out.append(Q[k[0]])
    return np.array(out)
def inner4(co,c=None,rear=True,lt=.3,it=30,wrim=.5,wblack=.5):
    """as inner3; the inner skin runs through the foot of the flank and along the rest of the shell edge"""
    global DD,FOOT; zz,v,X,d=depth_curve(co); DD=(zz,v); FOOT=feet(co,DD); X=FOOT; t,r=polar_of(X)
    import fit3
    real=fit3.lift_c; rs=fit3.solve; ot=fit3.tie_rows; kt=fit3.KTOP
    fit3.KTOP=[p for p in kt if p[0]<48]
    def fake(c_,v,px,off): return (X[:0],np.zeros(0,bool)) if v=="close_L" else real(c_,v,px,off)
    rim=segi("side2","thigh_carbon_front",["bg","IGN"],lambda P:(P[:,0]>640)&(P[:,1]<740))
    def s2(**kw):
        sv.SIL.append(("side2",rim,DC-.2,.7,"rear rim")); sv.RNG["rear rim"]=(-85,-48)
        kw["extra"]=[x for x in kw["extra"] if x is not None]+[rows_to(t,X[:,2],r,.5)]; return rs(**kw)
    # the weak tie under the shell must not pull the front up to the face
    def tr(g_,c_,w,off=0.0):
        th,z=[np.asarray(q,float) for q in g_]
        if not len(th): return None
        if w<=.15: k=~((th>38)&(z>20)&(z<112)); th,z=th[k],z[k]
        return ot((th,z),c_,w,off)
    fit3.lift_c=fake; fit3.solve=s2; fit3.tie_rows=tr
    try: return fit3.inner3(co,c,rear,lt,it,wrim,wblack)
    finally: fit3.lift_c=real; fit3.solve=rs; fit3.tie_rows=ot; fit3.KTOP=kt
def both4(n=3,lt_i=.3,**k):
    co,_=face(**k); ci,_=inner4(co,rear=False,lt=lt_i)
    for i in range(n): co,ro=face(ci,co,it=25,**k); ci,ri=inner4(co,ci,it=15,lt=lt_i)
    return co,ci,ro,ri
def joint(co,ci,path,hs=(4,12,20,28,36,44,52,60,68,76,84,92,100,108,116)):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    q=np.load(S+"/hull.npz"); f,ax=plt.subplots(3,5,figsize=(26,16)); t=np.linspace(-180,180,721); fn=Rcomp(co)
    for a,h in zip(ax.ravel(),hs):
        k=np.abs(q["z"]-h).argmin(); r=q["R"][:,k]; a.plot(C0[0]+r*np.cos(q["th"]*RAD),C0[1]+r*np.sin(q["th"]*RAD),"k-",lw=.7)
        for R,col in((val(co,t,np.full(len(t),float(h)))[0],"r:"),(fn(t,np.full(len(t),float(h))),"r-"),(val(ci,t,np.full(len(t),float(h)))[0],"b-")): a.plot(C0[0]+R*np.cos(t*RAD),C0[1]+R*np.sin(t*RAD),col)
        for X,m in((CR3,"g^"),(FOOT,"ms")):
            i=np.abs(X[:,2]-h).argmin()
            if abs(X[i,2]-h)<2: a.plot(X[i,0],X[i,1],m)
        a.set_title(f"z={h}"); a.set_aspect("equal"); a.set_xlim(-42,42); a.set_ylim(-46,40); a.grid(alpha=.4)
    plt.tight_layout(); plt.savefig(path,dpi=60); plt.close()
if __name__=="__main__" and False:
    co,ci,ro,ri=both4(); rows(ro); print(" inner"); rows(ri); np.savez(S+"/fit4.npz",co=co,ci=ci); joint(co,ci,S+"/joint.png")

def dump4(co,ci,path=str(HERE/"thigh_surface.json"),e=0.0):
    fit3.dump(co,ci,e,path) if False else None
    from fit3 import dump; dump(co,ci,e,path); d=json.load(open(path)); d["crest_px"]=[[round(float(a),2),round(float(b),2)] for a,b in CREST]; d["foot_depth"]=[[round(float(a),1),round(float(b),2)] for a,b in zip(*depth_curve(co)[:2])]; json.dump(d,open(path,"w"))
