"""Slits, thin skins, loose specks and closed hollows inside one part (deterministic rays, tree of boxes)."""
import os
for k in ("OMP_NUM_THREADS","TBB_NUM_THREADS","OPENBLAS_NUM_THREADS","NUMBA_NUM_THREADS"): os.environ.setdefault(k,"1")
import numpy as np
from numba import njit
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
STL=np.dtype([("n","<f4",3),("v","<f4",(3,3)),("a","<u2")])
def read(f): return np.fromfile(f,STL,offset=84)["v"].astype(float)

@njit(cache=True)
def build(lo,hi,c):
    n=len(c); idx=np.arange(n); m=4*n+8; nl=np.zeros((m,3)); nh=np.zeros((m,3)); a=np.zeros(m,np.int64); b=np.zeros(m,np.int64); kid=np.full(m,-1); cnt=1; a[0]=0; b[0]=n; st=[0]
    while st:
        k=st.pop(); i0=a[k]; i1=b[k]
        for d in range(3):
            x=np.inf; y=-np.inf
            for i in range(i0,i1): x=min(x,lo[idx[i],d]); y=max(y,hi[idx[i],d])
            nl[k,d]=x; nh[k,d]=y
        if i1-i0<=6: continue
        w=-1.; ax=0
        for d in range(3):
            x=np.inf; y=-np.inf
            for i in range(i0,i1): x=min(x,c[idx[i],d]); y=max(y,c[idx[i],d])
            if y-x>w: w=y-x; ax=d
        s=np.argsort(c[idx[i0:i1],ax]); idx[i0:i1]=idx[i0:i1][s]; q=(i0+i1)//2
        kid[k]=cnt; a[cnt]=i0; b[cnt]=q; a[cnt+1]=q; b[cnt+1]=i1; st.append(cnt); st.append(cnt+1); cnt+=2
    return idx,nl[:cnt],nh[:cnt],a[:cnt],b[:cnt],kid[:cnt]

@njit(cache=True)
def cast(o,d,A,E1,E2,N,idx,nl,nh,a,b,kid,tmin,tmax):
    n=len(o); T=np.full(n,np.inf); C=np.zeros(n); st=np.zeros(128,np.int64)
    for i in range(n):
        best=tmax; bj=-1; sp=0; st[0]=0; sp=1; inv=np.zeros(3)
        for q in range(3): inv[q]=1/d[i,q] if abs(d[i,q])>1e-300 else 1e300
        while sp>0:
            sp-=1; k=st[sp]; t0=0.; t1=best
            for q in range(3):
                u=(nl[k,q]-1e-6-o[i,q])*inv[q]; v=(nh[k,q]+1e-6-o[i,q])*inv[q]
                if u>v: u,v=v,u
                if u>t0: t0=u
                if v<t1: t1=v
            if t0>t1: continue
            if kid[k]>=0: st[sp]=kid[k]; st[sp+1]=kid[k]+1; sp+=2; continue
            for z in range(a[k],b[k]):
                j=idx[z]; dx,dy,dz=d[i]; px=dy*E2[j,2]-dz*E2[j,1]; py=dz*E2[j,0]-dx*E2[j,2]; pz=dx*E2[j,1]-dy*E2[j,0]; det=E1[j,0]*px+E1[j,1]*py+E1[j,2]*pz
                if abs(det)<1e-14: continue
                f=1/det; sx=o[i,0]-A[j,0]; sy=o[i,1]-A[j,1]; sz=o[i,2]-A[j,2]; u=f*(sx*px+sy*py+sz*pz)
                if u<0 or u>1: continue
                qx=sy*E1[j,2]-sz*E1[j,1]; qy=sz*E1[j,0]-sx*E1[j,2]; qz=sx*E1[j,1]-sy*E1[j,0]; v=f*(dx*qx+dy*qy+dz*qz)
                if v<0 or u+v>1: continue
                t=f*(E2[j,0]*qx+E2[j,1]*qy+E2[j,2]*qz)
                if tmin<t<best: best=t; bj=j
        if bj>=0: T[i]=best; C[i]=d[i,0]*N[bj,0]+d[i,1]*N[bj,1]+d[i,2]*N[bj,2]
    return T,C

class Tree:
    def __init__(s,V):
        n=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]); l=np.linalg.norm(n,axis=1); k=l>1e-9; s.V=V=V[k]; s.N=n[k]/l[k,None]; s.area=l[k]/2; s.E1=V[:,1]-V[:,0]; s.E2=V[:,2]-V[:,0]; s.t=build(V.min(1),V.max(1),V.mean(1))
    def cast(s,o,d,tmin=1e-4,tmax=3.): return cast(np.ascontiguousarray(o),np.ascontiguousarray(d),s.V[:,0].copy(),s.E1,s.E2,s.N,*s.t,tmin,tmax)
    def sample(s,dens=8.,kmin=4000,kmax=120000,seed=5):
        r=np.random.default_rng(seed); k=int(np.clip(s.area.sum()*dens,kmin,kmax)); f=np.sort(r.choice(len(s.area),k,p=s.area/s.area.sum())); u=np.sqrt(r.random((k,1))); w=r.random((k,1)); v=s.V[f]
        return (1-u)*v[:,0]+u*(1-w)*v[:,1]+u*w*v[:,2],s.N[f],s.area.sum()/k

def groups(P,r=.7):
    if len(P)==0: return []
    p=cKDTree(P).query_pairs(r,output_type="ndarray"); g=connected_components(coo_matrix((np.ones(len(p)),(p[:,0],p[:,1])),(len(P),)*2),directed=False)[1]; return [np.flatnonzero(g==i) for i in range(g.max()+1)]

def pieces(V):
    q=np.round(V.reshape(-1,3),5); u,i=np.unique(q,axis=0,return_inverse=True); F=i.reshape(-1,3); e=np.r_[F[:,:2],F[:,1:]]; g=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(u),)*2),directed=False)[1][F[:,0]]
    vol=np.einsum("ij,ij->i",V[:,0],np.cross(V[:,1],V[:,2]))/6; o=[]
    for k in np.unique(g): s=g==k; o.append((float(vol[s].sum()),int(s.sum()),V[s].reshape(-1,3).mean(0).round(2).tolist()))
    return sorted(o,key=lambda x:-abs(x[0]))

def measure(V,dens=8.,**k):
    t=Tree(V); P,N,ar=t.sample(dens,**k); g,c=t.cast(P,N); w,cw=t.cast(P,-N); s=c<-.85; m=cw>.85; r=dict(area=float(t.area.sum()),slit={x:float(ar*(s&(g<x)).sum()/2) for x in (.05,.1,.15,.2,.3)},skin={x:float(ar*(m&(w<x)).sum()/2) for x in (.1,.2,.4,.6)})
    for key,sel,x in (("slits",s&(g<.15),g),("skins",m&(w<.4),w)):
        Q=(P+N*(g/2)[:,None] if key=="slits" else P-N*(w/2)[:,None])[sel]; xs=x[sel]; o=[]
        for i in groups(Q): o.append(dict(mm2=round(float(ar*len(i)/2),3),lo=Q[i].min(0).round(2).tolist(),hi=Q[i].max(0).round(2).tolist(),width=[round(float(q),3) for q in np.percentile(xs[i],(5,50,95))]))
        r[key]=sorted(o,key=lambda q:-q["mm2"]); r[key+"_pts"]=Q
    r["bodies"]=pieces(V); return r
