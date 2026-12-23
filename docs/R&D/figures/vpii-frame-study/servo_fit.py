"""Kiểm sơ bộ: hộp servo có nằm trọn trong concept co 3,5 mm không (gối trong đùi, khuỷu trong bắp tay / cẳng tay). Chỉ tính toán."""
import numpy as np,trimesh,itertools
c=trimesh.load("docs/vipla/frames/VPII/concept.stl"); print("kín:",c.is_watertight)
MARG=3.5
import shapely
from shapely.geometry import Polygon
from shapely.ops import unary_union
SL={}
def slab(k):   # lát ngang mỗi 2 mm, nhanh hơn contains() trên lưới
    if k not in SL:
        q=c.section(plane_origin=[0,0,2*k+.5],plane_normal=[0,0,1])
        SL[k]=unary_union([Polygon(d[:,:2]).buffer(0) for d in q.discrete if len(d)>3]) if q is not None else Polygon()
        shapely.prepare(SL[k])
    return SL[k]
def inside(p):
    k=np.round((p[:,2]-.5)/2).astype(int); o=np.zeros(len(p),bool)
    for u in np.unique(k): m=k==u; o[m]=shapely.contains_xy(slab(int(u)),p[m,0],p[m,1])
    return o
def frame(ax,down):
    x=np.array(ax,float);x/=np.linalg.norm(x); z=np.array(down,float);z-=z.dot(x)*x;z/=np.linalg.norm(z); return np.c_[x,np.cross(z,x),z]
def fit(center,Rm,size,m=MARG):
    s=np.array(size)/2+m; g=np.array(list(itertools.product(*[np.linspace(-k,k,6) for k in s]))); g=g[(np.abs(g)>=s-1e-6).any(1)]
    return inside(center+g@Rm.T).mean()
def search(name,A,B,ax,size,ts,xs,ys):
    Rm=frame(ax,np.array(A,float)-B); A=np.array(A,float);B=np.array(B,float);n=np.linalg.norm(A-B); best=[]
    for t in ts:
        o=B+(A-B)*t/n
        r=max(((fit(o+Rm@[x,y,0],Rm,size),-abs(y),x,y) for x in xs for y in ys)); best.append((t,round(r[0]*100),r[2],r[3]))
    print(f"{name} (chi dài {n:.0f} mm, hộp {size}): cách khớp dưới -> % vừa, lệch x, lệch y"); [print("  ",b) for b in best]
hip,knee,ank=(24.2,7.61,220.5),(46.97,7.19,144.5),(58.8,-1.2,42.5); ax=(.9935,.0181,.1124)
X=np.arange(-8,9,4);Y=np.arange(-12,13,4)
search("servo gối STS3032 trong đùi",hip,knee,ax,(28.5,12.1,23.2),(28,34,40,44,48),X,Y)
search("servo gối STS3032 nằm dọc trong đùi",hip,knee,ax,(28.5,23.2,12.1),(28,34,40,46,52),X,Y)
sh,el,wr=(72.2,-21.4,352.8),(74.15,-20.05,327.5),(103.3,4.9,237.5); ae=(.9485,-.1044,.2991)
search("servo khuỷu SC-2304 (dày 8) trong cẳng tay",el,wr,ae,(24.5,8,23.5),(38,46,54,62,70),X,Y)
search("servo khuỷu SCS0009 trong cẳng tay",el,wr,ae,(25.3,12.1,23.2),(38,46,54,62,70),X,Y)
search("servo khuỷu SC-2304 trong bắp tay",(57.7,-20.3,378.4),el,ae,(24.5,8,23.5),(16,22,28,34),X,Y)
