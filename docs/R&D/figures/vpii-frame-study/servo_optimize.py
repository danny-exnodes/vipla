"""Tìm chỗ đặt servo cổ chân, khuỷu, cổ tay cho lề giáp LỚN NHẤT. Tham số 1: thư mục segments (bản HEAD).
Lề = khoảng cách nhỏ nhất từ vỏ hộp servo tới mặt ngoài concept; hộp phải nằm trọn trong khâu mang nó. Hộp gồm thân + 1,5 mm thành ở mọi phía nếu W=1.5."""
import sys,itertools,numpy as np,trimesh,shapely
from shapely.geometry import Polygon
from scipy.ndimage import distance_transform_edt as edt
D=sys.argv[1]; O=np.array([-5.,-60.,0.]); N=(135,130,410)
gx,gy=np.meshgrid(np.arange(N[0])+O[0],np.arange(N[1])+O[1],indexing="ij")
def vox(path):
    m=trimesh.load(path); V=np.zeros(N,bool)
    for k in range(max(0,int(m.bounds[0,2])),min(N[2],int(m.bounds[1,2])+1)):
        s=m.section(plane_origin=[0,0,k+.37],plane_normal=[0,0,1])
        if s is None: continue
        for d in s.discrete:
            if len(d)>3: V[:,:,k]^=shapely.contains_xy(Polygon(d[:,:2]).buffer(0),gx,gy)
    return V
C=edt(np.pad(vox("docs/vipla/frames/VPII/concept.stl"),1))[1:-1,1:-1,1:-1]
SEG={}
def seg(*n):
    if n not in SEG:
        V=np.zeros(N,bool)
        for q in n: V|=vox(f"{D}/{q}.stl")
        SEG[n]=V
    return SEG[n]
def shell(sz,st=4):
    h=np.array(sz)/2; g=np.array(list(itertools.product(*[np.linspace(-k,k,int(2*k//st)+2) for k in h]))); return g[(np.abs(g)>=h-1e-6).any(1)]
def frame(ax,rot):
    a=np.array(ax,float);a/=np.linalg.norm(a); t=np.array([0,0,1.]) if abs(a[2])<.8 else np.array([0,1.,0]); u=t-t.dot(a)*a;u/=np.linalg.norm(u);v=np.cross(a,u);r=np.radians(rot); return np.c_[a,np.cos(r)*u+np.sin(r)*v,-np.sin(r)*u+np.cos(r)*v]
S={"SCS0009":(25.3,23.2,12.1,5.7),"SC-2304":(23.4,23.5,8.0,5.85)}   # dọc trục ra, dài, dày, trục ra lệch tâm
def run(title,links,servo,ax,ok=lambda sh:np.ones(len(sh),bool),rots=range(0,180,15),avoid=None,W=0.,top=1):
    L,l,t,off=S[servo]; V=seg(*links); E=C; ix=np.argwhere(V&(E>5))[::1]; ix=ix[(ix.sum(1)%2)==0]; c0=ix+O; best=[]
    for r in rots:
        for sgn in(1,-1):
            R=frame(ax,r); sh=c0+R[:,1]*off*sgn; k=ok(sh); c=c0[k]
            if not len(c): continue
            P=shell((L+2*W,l+2*W,t+2*W))@R.T; mn=np.full(len(c),99.); 
            for p in P:
                q=np.round(c+p-O).astype(int); q=np.clip(q,0,np.array(N)-1); d=E[q[:,0],q[:,1],q[:,2]]; d=np.where(V[q[:,0],q[:,1],q[:,2]],d,0); mn=np.minimum(mn,d)
            if avoid is not None:
                b,Rb,sb=avoid; pts=np.vstack([P*f for f in(1,.6,.2)]); 
                hit=np.zeros(len(c),bool)
                for p in pts: hit|=(np.abs((c+p-b)@Rb)<np.array(sb)/2+1.5).all(1)
                mn[hit]=0
            j=int(mn.argmax()); best.append((mn[j],r,sgn,c[j],sh[k][j],R,(L+2*W,l+2*W,t+2*W)))
    best.sort(key=lambda q:-q[0]); 
    if not best: print(f"{title} | {servo}: không có chỗ"); return None
    b=best[0]; print(f"{title} | {servo}: lề lớn nhất {b[0]:.1f} mm, xoay {b[1]}°, tâm {b[3].round(0).tolist()}, trục ra {b[4].round(0).tolist()}"); return b
def line_dist(P,ax):  # khoảng cách tới trục
    a=np.array(ax,float);a/=np.linalg.norm(a); P=np.array(P,float); return lambda x:np.linalg.norm((x-P)-np.outer((x-P)@a,a),axis=1)
al=(.9935,.0181,.1124); ae=(.9485,-.1044,.2991); EL=(74.15,-20.05,327.5); WR=(103.28,4.88,237.5); wa=(.3162,.2533,-.9142); AN=(58.81,-1.19,42.5)
if __name__=="__main__":
    de,da,dw=line_dist(EL,ae),line_dist(AN,al),line_dist(WR,wa); rng=lambda d,a,b:(lambda x:(d(x)>=a)&(d(x)<=b))
    for W in(0.,1.5):
        print(f"\n=== hộp = thân servo + thành {W} mm ===")
        for s in S:
            run("Khuỷu: servo trong bắp tay dưới",("uarm2_R",),s,ae,rng(de,16,45),W=W)
            run("Khuỷu: servo trong bắp tay, dời ổ xoay lên sát vai",("uarm2_R","uarm_R"),s,ae,rng(de,16,45),W=W)
            b=run("Khuỷu: servo trong cẳng tay",("farm_R",),s,ae,rng(de,16,45),W=W)
            run("Cổ tay: trong cẳng tay, trục dọc trùng trục cổ tay (≤2 mm)",("farm_R",),s,wa,rng(dw,0,2),W=W)
            run("Cổ tay: trong cẳng tay, trục dọc, 1 cặp răng (8-14 mm)",("farm_R",),s,wa,rng(dw,8,14),W=W)
            run("Cổ tay: thân servo trong bàn tay, trùng trục (≤2 mm)",("hand_R",),s,wa,rng(dw,0,2),W=W)
            run("Cổ chân gập: trong ống chân",("shin_R",),s,al,rng(da,25,75),W=W)
            run("Cổ chân nghiêng: trong bàn chân",("foot_R",),s,(0,1,0),lambda x:np.abs(x[:,0]-60)<8,W=W)
