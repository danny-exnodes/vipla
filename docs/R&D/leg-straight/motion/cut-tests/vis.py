import json, pathlib, numpy as np, numba as nb
G=pathlib.Path(__file__).parent
R="D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight/"
@nb.njit(nogil=True,cache=True,fastmath=True)
def raster(V,T,M,x0,y0,w,h):
    n=len(V); q=np.empty((n,3))
    for i in range(n):
        x,y,z=V[i,0],V[i,1],V[i,2]
        d=1.0/(M[2,0]*x+M[2,1]*y+M[2,2]*z+M[2,3])
        q[i,0]=(M[0,0]*x+M[0,1]*y+M[0,2]*z+M[0,3])*d-x0
        q[i,1]=(M[1,0]*x+M[1,1]*y+M[1,2]*z+M[1,3])*d-y0
        q[i,2]=d
    zb=np.zeros((h,w)); ib=np.full((h,w),-1,np.int32)
    for t in range(len(T)):
        a,b,c=T[t,0],T[t,1],T[t,2]
        ax,ay,bx,by,cx,cy=q[a,0],q[a,1],q[b,0],q[b,1],q[c,0],q[c,1]
        u0,u1=max(0,int(np.ceil(min(ax,bx,cx)))),min(w-1,int(np.floor(max(ax,bx,cx))))
        v0,v1=max(0,int(np.ceil(min(ay,by,cy)))),min(h-1,int(np.floor(max(ay,by,cy))))
        if u0>u1 or v0>v1: continue
        ar=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(ar)<1e-12: continue
        ia=1.0/ar
        for v in range(v0,v1+1):
            for u in range(u0,u1+1):
                l0=((bx-u)*(cy-v)-(by-v)*(cx-u))*ia; l1=((cx-u)*(ay-v)-(cy-v)*(ax-u))*ia; l2=1.0-l0-l1
                if l0>=-1e-6 and l1>=-1e-6 and l2>=-1e-6:
                    d=l0*q[a,2]+l1*q[b,2]+l2*q[c,2]
                    if d>zb[v,u]: zb[v,u]=d; ib[v,u]=t
    return ib,zb
def look(az,el,target,dist,f,size):
    a,e=np.radians(az),np.radians(el)
    d=np.array([-np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),np.sin(e)])
    c,z=np.asarray(target,float)+dist*d,-d
    x=np.cross(z,[0,0,1.0]); x/=np.linalg.norm(x)
    Q=np.stack([x,np.cross(z,x),z])
    return np.array([[f,0,size[0]/2-.5],[0,f,size[1]/2-.5],[0,0,1.]])@np.c_[Q,-Q@c]
def views(kin):
    """name -> (P 3x4, w, h, mm per px near the leg, x0,y0)"""
    out={}
    C=json.load(open(R+"cameras.json",encoding="utf-8")); F=np.linalg.inv(np.array(kin["frames"]["leg"]))
    for v in ("full","side2","back"):
        for s in "LR":
            q=C["views"][v]; K=np.array(q["K"]); Rt=np.c_[q["R"],q["t"]]
            M=K@Rt@(np.array(C["stance"][v][s])@F)
            c=M@np.r_[-50,5,130,1]
            out[f"concept {v} {s}"]=(M,1104,1472,float(c[2]/K[0,0]))
    t=[-45,5,138]
    for el in (-15,0,20):
        for az in range(0,360,30):
            f=5000/0.3; out[f"az{az} el{el}"]=(look(az,el,t,5000,f,(560,1000)),560,1000,0.3)
    return out
