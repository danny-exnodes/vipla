"""Can servos + side plates + rods go into the one-piece shell from the top? Search over height, fore-aft shift, pitch (and small sideways shift)."""
import pathlib, sys; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import numpy as np, numba as nb, math, kit, zone_shin as Zs
SV=dict(SCS0009=(23.3,12.1,21.45,25.25,28.45,5.7))
def box(c,e,h,st=2.0):
    c=np.asarray(c,float); g=[np.linspace(-1,1,max(2,int(2*q/st)+1)) for q in h]
    P=np.stack(np.meshgrid(*g,indexing="ij"),-1).reshape(-1,3); P=P[np.abs(P).max(1)>.999]
    return c+(P*np.array(h))@np.array(e)
def tube(a,b,r,n=8,st=2.0):
    a,b=np.asarray(a,float),np.asarray(b,float); d=b-a; L=np.linalg.norm(d); d/=L; u=np.cross(d,[1,0,0.1]); u/=np.linalg.norm(u); v=np.cross(d,u)
    t=np.linspace(0,L,int(L/st)+2); f=np.linspace(0,2*np.pi,n,endpoint=False)
    return (a+d*t[:,None,None]+r*(np.cos(f)[None,:,None]*u+np.sin(f)[None,:,None]*v)).reshape(-1,3)
def frame(tilt=-22,centres=((1.8,-23.8,-40.5),(1.8,-20.6,-65.7)),plates=True,rods=True,kind="SCS0009"):
    L,T,h0,H,Hs,off=SV[kind]; t=math.radians(tilt); c,s=math.cos(t),math.sin(t); eH,eL,eT=np.array([0,c,-s]),np.array([0,s,c]),np.array([1.,0,0]); q={}
    ank=np.array([0,-17.2,-112.5])
    for i,C in enumerate(centres):
        C=np.array(C); base=C-eH*H/2; q[f"case{i}"]=box(base+eH*h0/2,(eT,eL,eH),(T/2,L/2,h0/2))
        sh=base+off*eL; q[f"dome{i}"]=tube(sh+eH*h0,sh+eH*H,T/2,16); q[f"horn{i}"]=tube(sh+eH*H,sh+eH*(Hs+.5),3.2,10)
        sg=1 if i==0 else -1; tip=sh+eH*(Hs-1); a=tip+[sg*7.5,0,0]; q[f"crank{i}"]=tube(tip,a,1.8,6)
        if rods: q[f"rod{i}"]=tube(a,ank+[sg*7.5,7.5,-2],1.0,6)
    if plates:
        P=[]
        for z in np.arange(-108,-23,2.0):
            u=(z+23)/(-85.); y=-19+u*(1.8); hd=np.interp(z,[-108,-90,-60,-23],[4.0,4.0,5.0,5.5])
            P+=[[1.8*np.interp(z,[-108,-80],[0,1])+sd*w,y+e*hd,z] for sd in(1,-1) for w in(6.5,8.5) for e in(-1,-.5,0,.5,1)]
        q["plates"]=np.array(P)
    return q
def shellgrid(exprs,h=0.5):
    lo=np.array([-28,-50,-116.]); hi=np.array([30,14,2.]); g=[np.arange(lo[i],hi[i],h) for i in range(3)]
    P=np.stack(np.meshgrid(*g,indexing="ij"),-1).reshape(-1,3).astype(float); v=None
    for e in exprs:
        a=np.concatenate([kit.ev(e,P[i:i+400000]) for i in range(0,len(P),400000)]); v=a if v is None else np.minimum(v,a)
    return lo,h,v.reshape([len(q) for q in g]).astype(np.float32)
@nb.njit(parallel=True,cache=True,fastmath=True)
def clear(P,G,lo,h,dz,DY,PI,W,pv):
    o=np.empty((len(DY),len(PI),len(W)),np.float32); n0,n1,n2=G.shape
    for a in nb.prange(len(DY)):
        for b in range(len(PI)):
            c,s=math.cos(PI[b]),math.sin(PI[b])
            for w in range(len(W)):
                m=9.
                for k in range(len(P)):
                    x=P[k,0]+W[w]; y0,z0=P[k,1]-pv[1],P[k,2]-pv[2]
                    y=c*y0-s*z0+pv[1]+DY[a]; z=s*y0+c*z0+pv[2]+dz
                    i,j,l=(x-lo[0])/h,(y-lo[1])/h,(z-lo[2])/h
                    if i<0 or j<0 or l<0 or i>=n0-1 or j>=n1-1 or l>=n2-1: continue
                    I,J,K=int(i),int(j),int(l); p,q,r=i-I,j-J,l-K
                    v=(G[I,J,K]*(1-r)+G[I,J,K+1]*r)*(1-p)*(1-q)+(G[I+1,J,K]*(1-r)+G[I+1,J,K+1]*r)*p*(1-q)+(G[I,J+1,K]*(1-r)+G[I,J+1,K+1]*r)*(1-p)*q+(G[I+1,J+1,K]*(1-r)+G[I+1,J+1,K+1]*r)*p*q
                    if v<m: m=v
                    if m<-1: break
                o[a,b,w]=m
    return o
def search(P,G,lo,h,direction=1,need=0.2,top=112,verbose=True):
    DY=np.arange(-16,16.1,.5); PI=np.radians(np.arange(-40,40.1,2.)); W=np.arange(-1.5,1.51,.5); pv=np.array([0,-22.,-50.]); st=1.0
    import scipy.ndimage as nd
    reach=np.zeros((len(DY),len(PI),len(W)),bool); reach[len(DY)//2,len(PI)//2,len(W)//2]=True; se=nd.generate_binary_structure(3,3); worst=9.; trace=[]
    for i,dz in enumerate(np.arange(0,top,st)):
        C=clear(P,G,lo,h,direction*dz,DY,PI,W,pv); free=C>=need
        if i==0: c0=C[len(DY)//2,len(PI)//2,len(W)//2]; free|=reach
        r=nd.binary_dilation(reach,se,iterations=2)&free if i else reach
        r=nd.binary_propagation(r,se,mask=free)
        if not r.any(): return dict(ok=False,stuck_at=float(dz),best=float(np.where(nd.binary_dilation(reach,se,iterations=2),C,-9).max()),start=float(c0)),trace
        j=np.unravel_index(np.where(r,C,-9).argmax(),C.shape); trace.append((float(dz),float(DY[j[0]]),float(np.degrees(PI[j[1]])),float(W[j[2]]),float(C[j])))
        reach=r
    return dict(ok=True,start=float(c0),tightest=min(t[4] for t in trace)),trace
if __name__=="__main__":
    f=Zs.fields(); S=Zs.shapes()
    LAY={"brief":dict(),"higher":dict(tilt=-25,centres=((1.6,-20.6,-35.5),(3.2,-21.0,-61.6)))}
    for ln,kw in LAY.items():
        for rods in (True,False):
            q=frame(rods=rods,**kw); P=np.concatenate(list(q.values()))
            if rods: print("==",ln,{k:round(float(kit.ev(f["D"],v).max()),2) for k,v in q.items()},"highest skin distance (<= -1.7 needed)")
            for nm,ex in (("shell",["shin_shell"]),("shell+strip+lining",list(S))):
                lo,h,G=shellgrid([S[n] for n in ex])
                for dr,dn in((1,"top"),(-1,"below")):
                    for need in((0.5,0.3,0.15,0.0,-0.15) if dr>0 else (0.0,)):
                        r,t=search(P,G,lo,h,dr,need)
                        if r["ok"]: break
                    print(ln,"rods" if rods else "no rods",nm,"from",dn,"gap",need,r, [tuple(round(x,1) for x in a) for a in t[::14]] if r["ok"] else "")
