"""Chỗ đặt servo cổ chân, cổ tay, khuỷu, gối: tìm vị trí + góc xoay quanh chi sao cho hộp nằm trong concept co vào `m` mm.
Mỗi lát ngang chỉ lấy mảng chứa trục chi; mảng rộng hơn 75 mm bị coi là dính thân và loại."""
import numpy as np,trimesh,itertools,shapely
from shapely.geometry import Polygon,Point
c=trimesh.load("docs/vipla/frames/VPII/concept.stl"); SL={}
def slab(k):
    if k not in SL:
        q=c.section(plane_origin=[0,0,2*k+.5],plane_normal=[0,0,1]); SL[k]=[Polygon(d[:,:2]).buffer(0) for d in q.discrete if len(d)>3] if q is not None else []
    return SL[k]
class Limb:
    def __init__(s,A,B): s.A=np.array(A,float); s.B=np.array(B,float); s.c={}
    def at(s,z): t=(z-s.B[2])/(s.A[2]-s.B[2]); return s.B+(s.A-s.B)*t
    def poly(s,k):
        if k not in s.c:
            z=2*k+.5; p=Point(*s.at(np.clip(z,s.B[2],s.A[2]))[:2]); g=min(slab(k),key=lambda q:q.distance(p),default=Polygon())
            b=g.bounds if not g.is_empty else (0,0,0,0)
            if g.is_empty or g.distance(p)>6 or b[2]-b[0]>75: g=Polygon()
            shapely.prepare(g); s.c[k]=g
        return s.c[k]
    def inside(s,P):
        k=np.round((P[:,2]-.5)/2).astype(int); o=np.zeros(len(P),bool)
        for u in np.unique(k): m=k==u; o[m]=shapely.contains_xy(s.poly(int(u)),P[m,0],P[m,1])
        return o.mean()
def surf(size,m):
    h=np.array(size)/2+m; g=np.array(list(itertools.product(*[np.linspace(-k,k,6) for k in h]))); return g[(np.abs(g)>=h-1e-6).any(1)]
def best(L,size,ax,m,t0,t1,rots=(0,),grid=range(-12,13,3)):
    d=L.A-L.B;n=np.linalg.norm(d);d/=n; x=np.array(ax,float);x-=x.dot(d)*d;x/=np.linalg.norm(x);y=np.cross(d,x);G=surf(size,m);res=[]
    for r in rots:
        a=np.radians(r);X=np.cos(a)*x+np.sin(a)*y;Y=np.cross(d,X);R=np.c_[X,Y,d]
        for t in np.arange(t0,t1+.1,4):
            for u,v in itertools.product(grid,grid):
                C=L.B+d*t+X*u+Y*v; res.append((round(L.inside(C+G@R.T),3),-abs(u)-abs(v),t,u,v,r))
    return sorted(res,reverse=True)
S={"STS3032 dày 12":(27.5,12,23),"SCS0009 dày 12":(25.3,12.1,23.2),"SC-2304 dày 8":(23.4,8,23.5)}
hip,kn,an=(24.2,7.6,220.5),(46.97,7.2,136.5),(58.8,-1.2,42.5); el,wr=(74.15,-20.05,327.5),(103.3,4.9,237.5)
al=(.9935,.0181,.1124); ae=(.9485,-.1044,.2991)
def show(t,L,names,ax,t0,t1,**k):
    print("\n"+t)
    for n in names:
        for m in(3.5,2.0):
            b=best(L,S[n],ax,m,t0,t1,**k); ok=[q for q in b if q[0]>=.995]; q=b[0]
            print(f"  {n:15s} lề {m}: tốt nhất {q[0]*100:.0f} % tại {q[2]:.0f} mm trên khớp dưới, lệch ({q[3]},{q[4]}), xoay {q[5]}°"+(f"; vừa trọn trong khoảng {min(o[2] for o in ok):.0f}-{max(o[2] for o in ok):.0f} mm" if ok else ""))
if __name__=="__main__":
    G=surf((28.5,23.2,12.1),3.5); T=Limb((24.2,7.6,220.5),(46.97,7.2,152.5)); d=T.A-T.B; d/=np.linalg.norm(d); x=np.array(al); x-=x.dot(d)*d; x/=np.linalg.norm(x); Y=np.cross(d,x)
    print("Servo gối nằm ngang trong đùi, lề 3,5:",{t:[int(100*T.inside(T.B+d*t+x*u-Y*5.8+G@np.c_[x,Y,d].T)) for u in (0,4,8)] for t in (30,32,34)},"(% vừa, lệch ngang 0/4/8 mm)")
    show("Cổ chân gập: servo trong ống chân, trục song song trục cổ chân",Limb(kn,an),list(S)[1:],al,24,78)
    show("Cẳng tay: servo cổ tay / khuỷu, trục song song trục khuỷu",Limb(el,wr),list(S)[1:],ae,14,80,rots=(0,45,90,135))
    F=Limb((58.8,8,30),(58.8,8,2)); 
    print("\nCổ chân nghiêng: servo trong bàn chân (trục trước-sau)")
    for n in list(S)[1:]:
        a,b,h=S[n]
        for name,sz in(("nằm",(h,a,b)),("dựng",(b,a,h))):
            for m in(3.5,2.):
                G=surf(sz,m); r=max((round(F.inside(np.array([58.8+u,y,z])+G),3),u,y,z) for u in(-6,-3,0,3,6) for y in range(-12,34,4) for z in range(8,36,3)); print(f"  {n} {name}, lề {m}: {r[0]*100:.0f} % tại lệch x {r[1]}, y {r[2]}, z {r[3]}")
    print("\nHai servo xếp dọc trong cẳng tay (cổ tay dưới, khuỷu trên), tâm cách nhau >= 25 mm, tâm trên <= 72 mm (chừa khối khuỷu)")
    L=Limb(el,wr)
    for n in list(S)[1:]:
        for m in(3.5,2.0):
            b=best(L,S[n],ae,m,38,72,rots=(0,30,45,60,90,135)); top={}
            for q in b: top.setdefault(q[2],q)
            f,lo,hi=max(((min(top[i][0],top[j][0]),i,j) for i in top for j in top if j-i>=25)); print(f"  {n} lề {m}: {f*100:.0f} %, cổ tay {top[lo][2:]}, khuỷu {top[hi][2:]}")
