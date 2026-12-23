"""Fits the smooth shin skin of zone_shin.py to the white outlines of the concept and writes zone_shin_body.json (about 25 s).

    "$VIPLA_PY" zone_shin_fit.py [other output file]
Least squares on a radius table (Fourier in theta, B-spline in z): every camera ray through an outline pixel must touch the skin."""
import pathlib, sys; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import score, numpy as np, json
from kit import *
from scipy.interpolate import BSpline
C=np.array([1.5,-20.0])
VW=["full_R","full_L","side2","back_L","back_R"]
W={"full_R":1.2,"full_L":1.2,"side2":1.0,"back_L":.8,"back_R":.8}
def dens(P,step=1.0):
    P=np.r_[P,P[:1]]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; g=np.arange(0,s[-1],step)
    return np.c_[np.interp(g,s,P[:,0]),np.interp(g,s,P[:,1])]
def edge_points(v,ids=("shin_shell",),step=1.0,off=2.0):
    """outline points of the ids with label outside; returns px, outside label, outward normal"""
    L,_=score.reference(v); idx=[PARTS[i]["index"] for i in ids]
    out=[]
    from skimage.measure import find_contours
    import scipy.ndimage as nd
    m=np.isin(L,idx).astype(float)
    for c in find_contours(nd.gaussian_filter(np.pad(m,1),0.8),0.5):
        q=c[:,::-1]-1
        if len(q)<30: continue
        q=dens(q[:-1],step)
        t=np.roll(q,-2,0)-np.roll(q,2,0); t/=np.maximum(np.hypot(*t.T),1e-9)[:,None]
        n=np.c_[t[:,1],-t[:,0]]
        a=q+n*off; ia=np.rint(a).astype(int); lab=L[ia[:,1].clip(0,1471),ia[:,0].clip(0,1103)]
        b=q-n*off; ib=np.rint(b).astype(int); lb=L[ib[:,1].clip(0,1471),ib[:,0].clip(0,1103)]
        if np.isin(lb,idx).mean()<np.isin(lab,idx).mean(): n,lab=-n,lb
        out.append((q,lab,n))
    return np.concatenate([o[0] for o in out]),np.concatenate([o[1] for o in out]),np.concatenate([o[2] for o in out])
class Body:
    def __init__(s,K=5,zk=None):
        s.K=K; s.zk=np.arange(-126,14.1,7.0) if zk is None else zk
        s.t=np.r_[[s.zk[0]]*3,s.zk,[s.zk[-1]]*3]; s.nz=len(s.t)-4
        s.c=np.zeros((2*K+1,s.nz))
    def Bz(s,z,d=0):
        z=np.clip(z,s.zk[0]+1e-6,s.zk[-1]-1e-6)
        return np.stack([BSpline(s.t,np.eye(s.nz)[i],3)(z,nu=d) for i in range(s.nz)],1)
    def Ft(s,th,d=0):
        k=np.arange(1,s.K+1)
        if d==0: return np.c_[np.ones(len(th)),np.cos(np.outer(th,k)),np.sin(np.outer(th,k))]
        return np.c_[np.zeros(len(th)),-k*np.sin(np.outer(th,k)),k*np.cos(np.outer(th,k))]
    def R(s,th,z): return np.einsum('ij,jk,ik->i',s.Ft(th),s.c,s.Bz(z))
    def f(s,q):
        """approx signed distance at local points"""
        w=q[:,0]-C[0]; y=q[:,1]-C[1]; r=np.hypot(w,y); th=np.arctan2(y,w); z=q[:,2]
        F,B=s.Ft(th),s.Bz(z)
        R=np.einsum('ij,jk,ik->i',F,s.c,B); Rt=np.einsum('ij,jk,ik->i',s.Ft(th,1),s.c,B); Rz=np.einsum('ij,jk,ik->i',F,s.c,s.Bz(z,1))
        return (r-R)/np.sqrt(1+(Rt/R)**2+Rz**2), (r,th,z,R)
    def closest(s,v,px):
        o,d=ray(v,px); I=np.linalg.inv(F_leg[:3,:3]); o=loc(F_leg,o); d=d@I.T
        t0=float(np.median(d@(np.array([C[0],C[1],-60])-o))); t=np.arange(t0-40,t0+40,0.5)
        P=o+d[:,None]*t[None,:,None]; f,_=s.f(P.reshape(-1,3)); f=f.reshape(len(d),-1)
        i=f.argmin(1).clip(1,len(t)-2); k=np.arange(len(d))
        a,b,c=f[k,i-1],f[k,i],f[k,i+1]; h=np.clip(0.5*(a-c)/np.maximum(a-2*b+c,1e-6),-1,1)
        return o+d*(t[i]+h*0.5)[:,None]
def silhouettes():
    D=[]
    for v in VW:
        q,lab,n=edge_points(v)
        m=lab==0
        D.append((v,q[m],n[m]))
    return D
def fit(D,K=5,it=8,lz=6.0,lk=0.25,extra=None,zr=None,verbose=True):
    B=Body(K)
    # start: critic ellipses -> radius
    rows=np.array(critic("shin")); th=np.linspace(-np.pi,np.pi,73)[:-1]
    zz=np.arange(-124,12,2.0); T1,Z1=np.meshgrid(th,zz,indexing="ij")
    par=np.stack([np.interp(zz,rows[::-1,0],rows[::-1,j]) for j in range(1,6)])
    e=[]
    for j,z in enumerate(zz):
        cw,cy,a,b,ro=par[:,j]; r=np.linspace(1,45,400); w=C[0]+np.outer(np.cos(th),r)-cw; y=C[1]+np.outer(np.sin(th),r)-cy
        c0,s0=np.cos(ro*RAD),np.sin(ro*RAD); g=((w*c0+y*s0)/a)**2+((y*c0-w*s0)/b)**2
        e.append(r[(g>1).argmax(1)])
    e=np.array(e).T
    A=np.einsum('ij,ik->ijk',B.Ft(T1.ravel()),B.Bz(Z1.ravel())).reshape(T1.size,-1)
    # regulariser
    zg=np.arange(-125,13,1.5); Bz2=B.Bz(zg,2); Bz0=B.Bz(zg)
    k=np.r_[0,np.arange(1,K+1),np.arange(1,K+1)]
    Rg=[]
    for j in range(2*K+1):
        E0=np.zeros(((2*K+1)))
        E0[j]=1
        Rg.append(np.kron(E0,Bz2*lz*(1+0.3*k[j])))
        if k[j]>=3: Rg.append(np.kron(E0,Bz0*lk*(k[j]**2-1)/8))
        elif k[j]==2: Rg.append(np.kron(E0,Bz0*lk*0.02))
    Rg=np.concatenate(Rg)
    B.c=np.linalg.lstsq(np.r_[A*0.3,Rg*0.3],np.r_[e.ravel()*0.3,np.zeros(len(Rg))],rcond=None)[0].reshape(2*K+1,-1)
    for i in range(it):
        AA,bb,info=[],[],[]
        for v,q,n in D:
            p=B.closest(v,q); f,(r,t,z,R)=B.f(p)
            m=np.ones(len(z),bool)
            if zr is not None: m=zr(v,p,q,n)
            g=np.hypot(1,0)
            A=np.einsum('ij,ik->ijk',B.Ft(t[m]),B.Bz(z[m])).reshape(m.sum(),-1); w=W[v]*np.minimum(1,1.0/np.maximum(np.abs(f[m]),1e-3)/1.0)**0.5 if i>2 else np.full(m.sum(),W[v])
            q_=(r-R)/np.where(np.abs(f)<1e-9,1,f); 
            AA.append(A*w[:,None]*0.5); bb.append(r[m]*w*0.5); info.append((v,f[m],z[m],t[m]))
        if extra is not None:
            A,b=extra(B); AA.append(A); bb.append(b)
        AA.append(Rg); bb.append(np.zeros(len(Rg)))
        B.c=np.linalg.lstsq(np.concatenate(AA),np.concatenate(bb),rcond=None)[0].reshape(2*K+1,-1)
    if verbose:
        for v,f,z,t in info: print(f"{v:8s} n {len(f):4d} rms {np.sqrt((f**2).mean()):.2f} p95 {np.percentile(abs(f),95):.2f} mm")
    return B,info
ZR={("full_R",-1):(-99,-14),("full_R",1):(-105,-29),("full_L",-1):(-99,-13),("full_L",1):(-105,-33),("side2",-1):(-105,-38),("side2",1):(-99,-11),
    ("back_L",-1):(-80,-25),("back_L",1):(-88,-25),("back_R",-1):(-88,-25),("back_R",1):(-80,-25)}
def zr(v,p,q,n):
    s=np.where(n[:,0]>0,1,-1); lo=np.where(s>0,ZR[v,1][0],ZR[v,-1][0]); hi=np.where(s>0,ZR[v,1][1],ZR[v,-1][1])
    return (p[:,2]>lo)&(p[:,2]<hi)&(abs(n[:,0])>0.6)
from scipy.interpolate import PchipInterpolator
ST=np.array([(-34.8,-73.7),(-38,-73.5),(-42,-71.0),(-46,-67.7),(-50,-63.6),(-54,-59.8),(-58,-57.0),(-62,-55.9),(-66,-56.0),(-70,-56.8),(-74,-57.8),(-78,-58.9),(-82,-59.9),(-86,-60.9),(-90,-61.7),(-94,-62.4),(-98,-63.0),(-104,-63.5)])
te=PchipInterpolator(-ST[:,0],ST[:,1]+3.0)
_cl=Body.closest
def closest(s,v,px):
    p=_cl(s,v,px)
    if v!="side2": return p
    t=np.degrees(np.arctan2(p[:,1]-C[1],p[:,0]-C[0])); m=(t<te(np.clip(-p[:,2],35,104)))&(t>-115)&(p[:,2]<-40)&(p[:,2]>-103)
    if m.any():
        o,d=ray(v,px[m]); I=np.linalg.inv(F_leg[:3,:3]); o=loc(F_leg,o); d=d@I.T
        t0=np.einsum('ij,ij->i',p[m]-o,d); u=np.arange(-14,14,.1)
        Q=o+d[:,None]*(t0[:,None]+u)[...,None]; a=np.degrees(np.arctan2(Q[...,1]-C[1],Q[...,0]-C[0]))-te(np.clip(-Q[...,2],35,104))
        i=np.abs(np.where(np.abs(a)>90,1e3,a)).argmin(1); w=Q[np.arange(m.sum()),i]; e=w[:,:2]-C; w[:,:2]+=0.35*e/np.linalg.norm(e,axis=1,keepdims=True); p[m]=w      # the rounded lip loses about 0.35
    return p
Body.closest=closest
# tongue corner on the outer side curls in a little below z -106 (full_L does not show it)
REC=0.75; AZ=-68.6
def extra(B):
    """the calf panel must stay behind the outer window edge as seen from side2"""
    zz=np.arange(-101,-43,1.5); th=np.arange(-108,-60,4.0); T1,Z1=np.meshgrid(th,zz,indexing="ij"); t,z=T1.ravel(),Z1.ravel()
    e=te(-z); m=t<e-2; t,z,e=t[m],z[m],e[m]
    Re=B.R(np.radians(e),z); lim=(Re*np.cos(np.radians(e-AZ))+REC)/np.cos(np.radians(t-AZ)); R=B.R(np.radians(t),z)
    v=R>lim-0.15; t,z,lim=t[v],z[v],lim[v]
    if not v.any(): return np.zeros((1,B.c.size)),np.zeros(1)
    A=np.einsum('ij,ik->ijk',B.Ft(np.radians(t)),B.Bz(z)).reshape(len(t),-1); return A*0.5,lim*0.5
ZR2=dict(ZR); ZR2[("full_R",-1)]=(-99,-10.5); ZR2[("full_L",-1)]=(-99,-10.0); ZR.update(ZR2)
if __name__=="__main__":
    D=silhouettes()
    B,info=fit(D,K=5,it=16,zr=zr,lz=4.0,lk=0.25,extra=extra)
    json.dump(dict(note="Skin of the shin, frame F_shin: radius R(theta, z) around the vertical axis (w, y) = axis. Rows: 1, cos k*theta (k=1..K), sin k*theta; columns: cubic B-spline in z on 'knots' (clamped). Fitted to the white outline in full_R, full_L, side2, back_L, back_R (stance 'view'); in side2 the rear outline is the outer edge of the calf window.",axis=C.tolist(),K=B.K,knots=B.zk.tolist(),coef=np.round(B.c,4).tolist()),open(sys.argv[1] if len(sys.argv)>1 else HERE/"zone_shin_body.json","w"),indent=0)
