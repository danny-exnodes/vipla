"""wall thickness: largest ball that fits inside, from the 0.15 mm voxel distance map (medial), reported as share of volume that a 0.55 mm opening removes, with places"""
import sys;sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build")
import kit,numpy as np,trimesh,scipy.ndimage as nd
O="D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/out-armour/print"
for n,m in kit.load(O).items():
    t=m.tm(); h=.15; lo=t.bounds[0]-.6; N=np.ceil((t.bounds[1]+.6-lo)/h).astype(int)
    # parity fill along x
    from numba import njit
    V=t.triangles; G=np.zeros((N[0]+1,N[1],N[2]),np.int8)
    @njit(cache=False)
    def fill(V,G,lo,h):
        for k in range(len(V)):
            a,b,c=V[k,0],V[k,1],V[k,2]
            ar=(b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1])
            if abs(ar)<1e-12: continue
            y0=int(np.ceil((min(a[1],b[1],c[1])-lo[1])/h-.5+1.3e-5));y1=int(np.floor((max(a[1],b[1],c[1])-lo[1])/h-.5+1.3e-5));z0=int(np.ceil((min(a[2],b[2],c[2])-lo[2])/h-.5+.7e-5));z1=int(np.floor((max(a[2],b[2],c[2])-lo[2])/h-.5+.7e-5))
            for j in range(y0,y1+1):
                for l in range(z0,z1+1):
                    y=lo[1]+(j+.5-1.3e-5)*h;z=lo[2]+(l+.5-.7e-5)*h
                    u=((y-a[1])*(c[2]-a[2])-(z-a[2])*(c[1]-a[1]))/ar;v=((b[1]-a[1])*(z-a[2])-(b[2]-a[2])*(y-a[1]))/ar
                    if u<0 or v<0 or u+v>1: continue
                    x=a[0]+u*(b[0]-a[0])+v*(c[0]-a[0]);i=int(np.ceil((x-lo[0])/h-.5));G[max(0,i),j,l]^=1
    fill(np.ascontiguousarray(V),G,lo,h); G=(np.cumsum(G,0)[:-1]%2)==1
    D=nd.distance_transform_edt(G)*h; o=[]
    for w in (.55,.75):
        E=nd.distance_transform_edt(~(D>w/2+.02))*h<=w/2+.12; b=G&~E; L,k=nd.label(b); s=np.bincount(L.ravel())[1:]*h**3; top=np.argsort(-s)[:4]
        o.append((w,round(b.sum()*h**3,1),[(round(float(s[i]),1),(lo+np.array(nd.center_of_mass(L==i+1))*h).round(0).tolist()) for i in top if s[i]>1.0]))
    print(n,round(t.volume),"vox",round(G.sum()*h**3),"watertight",t.is_watertight,o)
