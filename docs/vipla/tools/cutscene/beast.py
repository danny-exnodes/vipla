"""Quái thú dựng bằng mã: hình khối là hợp mượt của các ống thon quanh bộ xương, trọng số da lấy thẳng từ khoảng cách tới xương. beast.py <ra.npz> [seed]"""
import sys,numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
import fast_simplification as FS
out=sys.argv[1]; rng=np.random.default_rng(int(sys.argv[2]) if len(sys.argv)>2 else 1); V=lambda *a:np.array(a,float)
B={}  # tên: (đầu, cuối, bán kính đầu, bán kính cuối, cha)
def b(n,p,q,r0,r1,cha): B[n]=(V(*p),V(*q),r0,r1,cha)
b("hong",(0,-1.15,1.42),(0,-.35,1.55),.46,.52,None); b("nguc",(0,-.35,1.55),(0,.65,1.85),.56,.74,"hong"); b("co",(0,.65,1.95),(0,1.35,2.0),.6,.42,"nguc")
b("dau",(0,1.35,2.0),(0,1.85,1.95),.40,.33,"co"); b("mom",(0,1.85,1.93),(0,2.5,1.72),.28,.17,"dau"); b("ham",(0,1.45,1.72),(0,2.38,1.42),.22,.12,"dau")
b("duoi1",(0,-1.15,1.42),(0,-2.0,1.3),.42,.27,"hong"); b("duoi2",(0,-2.0,1.3),(0,-2.85,1.02),.27,.17,"duoi1"); b("duoi3",(0,-2.85,1.02),(0,-3.7,1.1),.17,.05,"duoi2")
for s,t in ((1,"T"),(-1,"P")):
    b("vai"+t,(.5*s,.55,1.85),(.98*s,.30,1.1),.46,.27,"nguc"); b("cang"+t,(.98*s,.30,1.1),(.92*s,.75,.42),.30,.19,"vai"+t); b("ban"+t,(.92*s,.75,.42),(.95*s,1.12,.14),.20,.17,"cang"+t)
    b("dui"+t,(.42*s,-1.0,1.4),(.72*s,-.55,.85),.42,.26,"hong"); b("ong"+t,(.72*s,-.55,.85),(.66*s,-1.3,.46),.25,.14,"dui"+t); b("chan"+t,(.66*s,-1.3,.46),(.7*s,-.92,.12),.15,.15,"ong"+t)
N=list(B); h=.021; lo,hi=V(-1.55,-3.95,-.12),V(1.55,2.85,2.95); G=[np.arange(lo[i],hi[i],h,dtype=np.float32) for i in range(3)]
X,Y,Z=np.meshgrid(*G,indexing="ij"); 
def ong(P,n):
    p,q,r0,r1,_=B[n]; d=(q-p).astype(np.float32); w=[P[i]-np.float32(p[i]) for i in range(3)]; t=np.clip((w[0]*d[0]+w[1]*d[1]+w[2]*d[2])/float(d@d),0,1)
    return np.sqrt((w[0]-t*d[0])**2+(w[1]-t*d[1])**2+(w[2]-t*d[2])**2)-(r0+(r1-r0)*t)
k=.11; A=np.zeros_like(X)
for n in N:
    if n!="ham": A+=np.exp(np.clip(-ong((X,Y,Z),n)/k,-30,30))
D=-k*np.log(A+1e-12); H=ong((X,Y,Z),"ham"); D=np.minimum(D,H)                                # hàm không dính mõm nên miệng há
D=np.maximum(D,-9)
for s_ in (-1,1): D=np.maximum(D,-(np.sqrt((X-.31*s_)**2+((Y-1.93)/1.6)**2+(Z-2.10)**2)-.10))                       # hốc mắt
for s,a in ((.16,.050),(.07,.026),(.035,.013)):                                               # thớ cơ, da sần
    q=gaussian_filter(rng.standard_normal(X.shape).astype(np.float32),s/h*np.array([1,1,.7])); q/=q.std(); D+=a*(np.abs(q)-.8)*np.clip(1-(Y-1.15)*1.3,.22,1)     # mặt mịn hơn thân để thấy rõ hốc mắt, hàm
for y,z,r in ((.1,2.1,.2),):pass
v,f,_,_=marching_cubes(D,0,spacing=(h,)*3); v=v+lo
import trimesh; m=trimesh.Trimesh(v,f[:,::-1],process=False); c=m.split(only_watertight=False); m=trimesh.util.concatenate([x for x in c if len(x.faces)>3000]); m.fix_normals()
v,f=FS.simplify(m.vertices.astype(np.float32),m.faces.astype(np.int32),target_reduction=max(0,1-70000/len(m.faces)))
def trongso(P): 
    d=np.stack([ong(P.T,n) for n in N],1); w=np.exp(-(d-d.min(1,keepdims=True))/.075); i=np.argsort(-w,1)[:,:4]; w=np.take_along_axis(w,i,1); return i,w/w.sum(1,keepdims=True)
ix,w=trongso(v); Vs,Fs,Ms,Ix,Ws=[v],[f],[np.zeros(len(f),int)],[ix],[w]; n0=len(v)
def them(v,f,mat,xuong):
    global n0; Vs.append(v); Fs.append(f+n0); Ms.append(np.full(len(f),mat)); n0+=len(v); i=np.zeros((len(v),4),int); i[:,0]=N.index(xuong); w=np.zeros((len(v),4)); w[:,0]=1; Ix.append(i); Ws.append(w)
def sung(p,d,L,r,cong,xuong,mat=2,k=10,s=9):                                                   # gai, sừng, vuốt, răng: ống thon uốn cong
    p,d,cong=map(lambda a:np.array(a,float),(p,d,cong)); d/=np.linalg.norm(d); R=[]; 
    for j in range(s+1):
        t=j/s; c=p+d*L*t+cong*L*t*t; T=d+2*cong*t; T/=np.linalg.norm(T); a=np.cross(T,[.31,.17,.93]); a/=np.linalg.norm(a); e=np.cross(T,a); rr=r*(1-t)**.8+1e-3; g=np.arange(k)/k*2*np.pi
        R.append(c+rr*(1+.12*np.cos(3*g))[:,None]*(np.cos(g)[:,None]*a+np.sin(g)[:,None]*e))
    v=np.concatenate(R); q=[(j*k+i,j*k+(i+1)%k,(j+1)*k+(i+1)%k,(j+1)*k+i) for j in range(s) for i in range(k)]; them(v,np.array([(a,b,c) for a,b,c,d_ in q]+[(a,c,d_) for a,b,c,d_ in q]),mat,xuong)
line=[("hong",-.95,1.86,.42),("hong",-.55,2.0,.55),("nguc",-.1,2.12,.72),("nguc",.3,2.34,.85),("co",.72,2.44,.66),("co",1.08,2.36,.42),("duoi1",-1.4,1.66,.34),("duoi1",-1.8,1.52,.28),("duoi2",-2.3,1.32,.22),("duoi2",-2.7,1.16,.16)]
for x,y,z,L in line:
    for s in (-1,1): sung((.13*s,y,z-.08),(.34*s,-.35,1),L*rng.uniform(.8,1.1),L*.17,(0,-.35,0),x)
for s in (-1,1):
    sung((.22*s,1.5,2.22),(.7*s,-.3,.6),.95,.12,(.1*s,.75,.25),"dau"); sung((.3*s,1.6,2.05),(.9*s,-.1,.1),.45,.08,(0,.4,.1),"dau")
    for j in range(6): sung((.05*s+.13*s*(1-j/8),2.42-j*.12,1.66+j*.02),(.05*s,.05,-1),.27-.02*j,.042,(0,-.2,0),"mom"); sung((.09*s+.05*s*j/6,2.32-j*.12,1.50+j*.02),(.04*s,.05,1),.24-.016*j,.036,(0,-.2,0),"ham")
    for t in "TP"[(s<0):(s<0)+1]:
        for j in (-1,0,1): sung((.95*s+.13*j,1.18,.12),(.25*j,1,-.1),.34,.065,(0,0,-.32),"ban"+t); sung((.7*s+.1*j,-.86,.1),(.25*j,1,-.1),.24,.05,(0,0,-.3),"chan"+t)
    sung((.98*s,.25,1.15),(.4*s,-1,.2),.5,.09,(0,0,.4),"cang"+("T" if s>0 else "P"))
    e=trimesh.creation.icosphere(2,.075); them(e.vertices*[.8,1.7,.75]+[.29*s,1.93,2.09],np.array(e.faces),1,"dau")
for y_,z_,r_ in ((1.72,1.66,.12),(1.95,1.62,.09)):                                              # họng rực lửa
    e=trimesh.creation.icosphere(2,r_); them(e.vertices*[1.1,1.4,.5]+[0,y_,z_],np.array(e.faces),3,"dau")
np.savez(out,v=np.concatenate(Vs).astype(np.float32),f=np.concatenate(Fs).astype(np.int32),m=np.concatenate(Ms),ix=np.concatenate(Ix),w=np.concatenate(Ws).astype(np.float32),ten=np.array(N),dau=np.array([B[n][0] for n in N]),cuoi=np.array([B[n][1] for n in N]),cha=np.array([B[n][4] or "" for n in N]))
print("dinh",sum(map(len,Vs)),"mat",sum(map(len,Fs)))
