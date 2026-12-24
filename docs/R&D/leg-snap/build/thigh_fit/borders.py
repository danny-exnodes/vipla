import sys; sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight/build")
from kit import *
import score
LAB={}
def lab(v):
    if v not in LAB: LAB[v]=np.array(Image.open(HERE/f"ref/part-{v}.png")).astype(int)
    return LAB[v]
IDX={p["index"]:p["id"] for p in PARTS.values()}
def border(v,pid,off=3.0,step=1.0):
    """list of (point, inside id, outside label) along the outlines of a part"""
    out=[]
    for P in ref_polys(v,pid):
        Q=np.r_[P,P[:1]]; s=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))]
        g=np.arange(0,s[-1],step); q=np.c_[np.interp(g,s,Q[:,0]),np.interp(g,s,Q[:,1])]
        t=np.roll(q,-2,0)-np.roll(q,2,0); t/=np.maximum(np.hypot(*t.T),1e-9)[:,None]
        n=np.c_[t[:,1],-t[:,0]]
        A=0.5*np.sum(P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1])
        if A<0: n=-n
        L=lab(v); H,W=L.shape
        o=q+n*off; i=np.rint(o).astype(int); ok=(i[:,0]>=0)&(i[:,0]<W)&(i[:,1]>=0)&(i[:,1]<H)
        l=np.where(ok,L[i[:,1].clip(0,H-1),i[:,0].clip(0,W-1)],255)
        out.append((q,l))
    return out
def runs(l):
    r=[]; a=0
    for i in range(1,len(l)+1):
        if i==len(l) or l[i]!=l[a]: r.append((a,i,l[a])); a=i
    return r
if __name__=="__main__":
    for pid in [p["id"] for p in PARTS.values() if p["zone"]=="thigh"]:
        print("==",PARTS[pid]["index"],pid)
        for v in VIEWS:
            for k,(q,l) in enumerate(border(v,pid)):
                print("  ",v,k," ".join(f"{'bg' if c==0 else 'IGN' if c==255 else IDX[c]}:{b-a}({q[a][0]:.0f},{q[a][1]:.0f})" for a,b,c in runs(l) if b-a>4))
