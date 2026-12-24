"""Free room for a battery inside the trunk (straight pose)."""
import json, numpy as np, trimesh, numba as nb, time
from scipy import ndimage as nd
t=time.time(); R='docs/R&D/upper-body/whole/out/'; m=json.load(open(R+'manifest.json',encoding='utf8'))['parts']
H=0.5; lo=np.array([-75,-75,245.]); hi=np.array([75,75,425.]); N=((hi-lo)/H).astype(int)
@nb.njit(cache=True)
def solid(T,lo,H,nx,ny,nz):
    cross=np.zeros((nx,ny,nz+1),nb.int16)
    for k in range(len(T)):
        a,b,c=T[k,0],T[k,1],T[k,2]
        d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if d==0: continue
        i0=max(0,int(np.ceil((min(a[0],b[0],c[0])-lo[0])/H-.5))); i1=min(nx-1,int(np.floor((max(a[0],b[0],c[0])-lo[0])/H-.5)))
        j0=max(0,int(np.ceil((min(a[1],b[1],c[1])-lo[1])/H-.5))); j1=min(ny-1,int(np.floor((max(a[1],b[1],c[1])-lo[1])/H-.5)))
        for i in range(i0,i1+1):
            x=lo[0]+(i+.5)*H+1.37e-5
            for j in range(j0,j1+1):
                y=lo[1]+(j+.5)*H+2.11e-5
                u=((b[0]-x)*(c[1]-y)-(b[1]-y)*(c[0]-x))/d; v=((c[0]-x)*(a[1]-y)-(c[1]-y)*(a[0]-x))/d; w=1-u-v
                if u<0 or v<0 or w<0: continue
                z=u*a[2]+v*b[2]+w*c[2]; q=int(np.ceil((z-lo[2])/H-.5)); q=min(max(q,0),nz)
                cross[i,j,q]+= 1 if d>0 else -1
    return cross
occ=np.zeros(N,bool); own={}
names=[]
for p in m:
    M=trimesh.load(R+'stl/'+p['file'],process=False).triangles.astype(float)
    for s in ([1,-1] if p.get('copies',1)==2 else [1]):
        T=M*np.array([s,1,1.]); 
        if s<0: T=T[:,::-1]
        a,b=T.reshape(-1,3).min(0),T.reshape(-1,3).max(0)
        if (a>hi).any() or (b<lo).any(): continue
        c=solid(T,lo,H,*N); g=np.cumsum(c,2)[:,:,:-1]!=0
        # thin walls: add surface points
        n=np.floor((T.reshape(-1,3)-lo)/H).astype(int); k=((n>=0)&(n<N)).all(1); g[tuple(n[k].T)]=True
        if g.any(): own[p['name']+('' if s>0 else '_R')]=g; occ|=g
print(len(own),'parts',round(time.time()-t),'s')
np.savez_compressed('env/cache/upper-body/battery/occ.npz',occ=occ)
hull=nd.binary_closing(np.pad(occ[::2,::2,::2],14),nd.generate_binary_structure(3,1),iterations=12)[14:-14,14:-14,14:-14]
hull=nd.binary_fill_holes(hull); hull=np.kron(hull,np.ones((2,2,2),bool))[:N[0],:N[1],:N[2]]
print('closed-in volume cm3',hull.sum()*H**3/1e3,'free inside',(hull&~occ).sum()*H**3/1e3)
def best(free,size):
    s=np.round(np.array(size)/H).astype(int); I=np.pad((~free).astype(np.int32),((1,0),)*3).cumsum(0).cumsum(1).cumsum(2)
    if (s>=N).any(): return None
    a,b,c=s; X=lambda i,j,k:I[(slice(a,None) if i else slice(None,-a)),(slice(b,None) if j else slice(None,-b)),(slice(c,None) if k else slice(None,-c))]
    v=X(1,1,1)-X(0,1,1)-X(1,0,1)-X(1,1,0)+X(0,0,1)+X(0,1,0)+X(1,0,0)-X(0,0,0)
    return v,s
import itertools
C={'2x18650 (37x19x66)':(37,19,66),'2x14500 (29x15x51)':(29,15,51),'2x18350 (37x19x36)':(37,19,36),'2x18350 in line (19x19x71)':(19,19,71),'2S LiPo ~450 mAh (56x31x12)':(56,31,12),'2S LiPo ~850-1000 (72x35x15)':(72,35,15),'1x14500 (15x15x51)':(15,15,51),'1x18650 (19x19x66)':(19,19,66)}
frees={'as it is':hull&~occ}
core=[k for k in own if k.startswith(('t_chest_core',))]
o2=np.zeros(N,bool)
for k,g in own.items():
    if k not in core: o2|=g
frees['chest core may be hollowed']=hull&~o2
for f,F in frees.items():
    print('==',f)
    for n,z in C.items():
        r=[]
        for pz in set(itertools.permutations(z)):
            q=best(F,pz)
            if q is None: continue
            v,s=q; i=np.unravel_index(v.argmin(),v.shape); r.append((v[i]/s.prod(),pz,(lo+np.array(i)*H).round(1).tolist()))
        r.sort(); print(n,'blocked %.1f %%'%(100*r[0][0]),'box',r[0][1],'corner',r[0][2])
np.savez_compressed('env/cache/upper-body/battery/f.npz',hull=hull,o2=o2)
print(round(time.time()-t),'s')
