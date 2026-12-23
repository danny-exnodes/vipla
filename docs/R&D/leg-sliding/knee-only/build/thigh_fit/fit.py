import sys; S="D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight/build/thigh_fit"; sys.path.insert(0,S)
from borders import *
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.interpolate import BSpline
IR=np.linalg.inv(F_leg)
def leg_rays(v,px):
    o,d=ray(v,px); return IR[:3,:3]@o+IR[:3,3], d@IR[:3,:3].T
def leg_uv(v,P): return uv(v,pt(F_leg,P))
C0=np.array([-1.0,-5.0])
ZL,ZH,NZ,NT=-14.0,128.0,30,30
hz=(ZH-ZL)/(NZ-3); ht=360/NT
def b3(u):
    return np.stack([(1-u)**3,3*u**3-6*u*u+4,-3*u**3+3*u*u+3*u+1,u**3],-1)/6
def db3(u):
    return np.stack([-3*(1-u)**2,9*u*u-12*u,-9*u*u+6*u+3,3*u*u],-1)/6
def basis(th,z):
    """row indices of 16 coefs and weights, with derivatives"""
    a=(np.asarray(th)%360)/ht; i=np.floor(a).astype(int); u=a-i
    b=np.clip((np.asarray(z)-ZL)/hz,0,NZ-3-1e-6); j=np.floor(b).astype(int); w=b-j
    B,dB,Q,dQ=b3(u),db3(u)/(ht*RAD),b3(w),db3(w)/hz
    I=((i[:,None]+np.arange(-1,3))%NT)[:,:,None]*NZ+(j[:,None]+np.arange(4))[:,None,:]
    n=len(I)
    return I.reshape(n,16),(B[:,:,None]*Q[:,None,:]).reshape(n,16),(dB[:,:,None]*Q[:,None,:]).reshape(n,16),(B[:,:,None]*dQ[:,None,:]).reshape(n,16)
def val(c,th,z):
    I,W,Wt,Wz=basis(th,z); q=c[I]
    return (W*q).sum(1),(Wt*q).sum(1),(Wz*q).sum(1),I,W
def polar_of(P):
    x,y=P[:,0]-C0[0],P[:,1]-C0[1]; return np.degrees(np.arctan2(y,x)),np.hypot(x,y)
TT=np.arange(-70,70,0.5)
def closest(c,o,d,off,rng=None):
    """per ray min of f=(rho-R-off)/q ; returns f, I, W (d f/d c = -W/q), t"""
    t0=-(np.array([o[0],o[1]])-C0)@d[:,:2].T/ (d[:,:2]**2).sum(1)
    t=t0[:,None]+TT[None]
    P=o+d[:,None,:]*t[...,None]; sh=t.shape; P=P.reshape(-1,3)
    th,r=polar_of(P); R,Rt,Rz,I,W=val(c,th,P[:,2]); q=np.sqrt(1+(Rt/R)**2+Rz**2)
    f=((r-R-off)/q).reshape(sh)
    if rng is not None:
        f=np.where((((th-rng[0])%360)<(rng[1]-rng[0])).reshape(sh),f,1e3)
    k=f.argmin(1); m=np.arange(len(d))*sh[1]+k
    return f.reshape(-1)[m],I[m],W[m]/q[m,None],P[m]
def lift_c(c,v,px,off):
    """first hit of camera rays on the surface (leg coords)"""
    o,d=leg_rays(v,px)
    t0=-(o[:2]-C0)@d[:,:2].T/(d[:,:2]**2).sum(1)
    t=t0[:,None]+TT[None]; P=(o+d[:,None,:]*t[...,None]); sh=t.shape; Q=P.reshape(-1,3)
    th,r=polar_of(Q); R=val(c,th,Q[:,2])[0]; f=(r-R-off).reshape(sh)
    hit=(f[:,1:]<=0)&(f[:,:-1]>0); has=hit.any(1); k=np.where(has,hit.argmax(1),f.argmin(1).clip(0,sh[1]-2)); m=np.arange(len(d))
    a,b=f[m,k],f[m,k+1]; s=np.where(has,a/np.where(a==b,1,a-b),0)
    return P[m,k]+d*(s*0.5)[:,None],has
def smooth_ops(wt,wz,wtz):
    rows=[];n=0;I=[];J=[];V=[]
    def add(lst,w):
        nonlocal n
        for (i,j,v) in lst: I.append(n);J.append((i%NT)*NZ+j);V.append(v*w)
        n+=1
    for i in range(NT):
        for j in range(NZ):
            add([(i-1,j,1),(i,j,-2),(i+1,j,1)],wt)
            if 0<j<NZ-1: add([(i,j-1,1),(i,j,-2),(i,j+1,1)],wz)
            if j<NZ-1: add([(i,j,1),(i+1,j,-1),(i,j+1,-1),(i+1,j+1,1)],wtz)
    return sp.csr_matrix((V,(I,J)),(n,NT*NZ))
def third_ops(wt,wz):
    n=0;I=[];J=[];V=[]
    for i in range(NT):
        for j in range(NZ):
            for k,v in enumerate((-1,3,-3,1)): I.append(n);J.append(((i+k)%NT)*NZ+j);V.append(v*wt)
            n+=1
            if j<NZ-3:
                for k,v in enumerate((-1,3,-3,1)): I.append(n);J.append(i*NZ+j+k);V.append(v*wz)
                n+=1
    return sp.csr_matrix((V,(I,J)),(n,NT*NZ))
