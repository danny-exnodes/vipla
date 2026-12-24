"""where are the slits of one part? python slits.py <stl folder> part [part...]"""
import os,sys,pathlib,numpy as np,trimesh,psutil
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
from numba import njit,prange
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
@njit(parallel=True,fastmath=True,cache=True)
def cast(o,d,a,e1,e2,nrm,tmin,tmax,lo,hi):
    n,m=len(o),len(a);T=np.full(n,np.inf);C=np.zeros(n)
    for i in prange(n):
        ox,oy,oz=o[i];dx,dy,dz=d[i];best=tmax;bj=-1
        ax=min(ox,ox+dx*tmax);bx=max(ox,ox+dx*tmax);ay=min(oy,oy+dy*tmax);by=max(oy,oy+dy*tmax);az=min(oz,oz+dz*tmax);bz=max(oz,oz+dz*tmax)
        for j in range(m):
            if lo[j,0]>bx or hi[j,0]<ax or lo[j,1]>by or hi[j,1]<ay or lo[j,2]>bz or hi[j,2]<az: continue
            px=dy*e2[j,2]-dz*e2[j,1];py=dz*e2[j,0]-dx*e2[j,2];pz=dx*e2[j,1]-dy*e2[j,0]
            det=e1[j,0]*px+e1[j,1]*py+e1[j,2]*pz
            if abs(det)<1e-14: continue
            f=1/det;sx=ox-a[j,0];sy=oy-a[j,1];sz=oz-a[j,2]
            u=f*(sx*px+sy*py+sz*pz)
            if u<0 or u>1: continue
            qx=sy*e1[j,2]-sz*e1[j,1];qy=sz*e1[j,0]-sx*e1[j,2];qz=sx*e1[j,1]-sy*e1[j,0]
            v=f*(dx*qx+dy*qy+dz*qz)
            if v<0 or u+v>1: continue
            t=f*(e2[j,0]*qx+e2[j,1]*qy+e2[j,2]*qz)
            if tmin<t<best: best=t;bj=j
        if bj>=0: T[i]=best;C[i]=dx*nrm[bj,0]+dy*nrm[bj,1]+dz*nrm[bj,2]
    return T,C
def rays(m,k,seed=5,wall=False,tmax=1.0):
    rng=np.random.default_rng(seed);f=rng.choice(len(m.faces),k,p=m.area_faces/m.area);tr=m.triangles[f];r=np.sqrt(rng.random((k,1)));s=rng.random((k,1))
    pt=(1-r)*tr[:,0]+r*(1-s)*tr[:,1]+r*s*tr[:,2];n=np.ascontiguousarray(np.asarray(m.face_normals)[f].astype(float));t=np.asarray(m.triangles).astype(float)
    g,co=cast(np.ascontiguousarray(pt),-n if wall else n,np.ascontiguousarray(t[:,0]),t[:,1]-t[:,0],t[:,2]-t[:,0],np.asarray(m.face_normals,float),1e-3,tmax,t.min(1),t.max(1))
    return pt,n,g,co
def clusters(p,r=0.8):
    """groups of points; cells of r/2, cells within r are joined"""
    if len(p)==0: return []
    q,i=np.unique(np.floor(p/(r/2)).astype(int),axis=0,return_inverse=True); i=i.ravel()
    e=cKDTree(q).query_pairs(2.01,output_type="ndarray")
    from scipy.sparse import coo_matrix
    k,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(q),len(q))),directed=False)
    o=np.argsort(l[i],kind="stable"); return np.split(o,np.cumsum(np.bincount(l[i],minlength=k))[:-1])
if __name__=="__main__":
    S=pathlib.Path(sys.argv[1]);X=float(os.environ.get("X",.15));K=int(os.environ.get("K",60000));wall="WALL" in os.environ
    for n in sys.argv[2:]:
        m=trimesh.load(S/f"{n}.stl");pt,nn,g,co=rays(m,K,wall=wall);h=((co>.7) if wall else (co<-.85))&(g<X);w=m.area/K
        print(f"== {n}: faces {len(m.faces)} bbox {np.round(m.bounds,1).tolist()} vol {m.volume:.2f}; total {'wall' if wall else 'slit'} area <{X}: {h.sum()*w/(1 if wall else 2):.1f}")
        P,N,Gp=pt[h],nn[h],g[h]
        for c in sorted(clusters(P),key=len,reverse=True)[:int(os.environ.get("TOP",9))]:
            if len(c)*w/2<.1: continue
            u=np.linalg.svd(N[c],full_matrices=False)[2][0]
            print(f"   area {len(c)*w/(1 if wall else 2):6.1f}  at {np.round(np.median(P[c],0),1).tolist()} box {np.round(P[c].min(0),1).tolist()} {np.round(P[c].max(0),1).tolist()} width p5/50/95 {np.round(np.percentile(Gp[c],[5,50,95]),3).tolist()} normal {np.round(u,2).tolist()} parallel {np.mean(np.abs(N[c]@u)>.95):.2f}")
