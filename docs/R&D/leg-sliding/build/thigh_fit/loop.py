from solve import *
def ring_mesh(c,off=0.0,z0=-6,z1=121,nt=240,nz=160,cut=True):
    th=np.linspace(-180,180,nt,endpoint=False); z=np.linspace(z0,z1,nz)
    T,H=np.meshgrid(th,z,indexing="ij"); R=val(c,T.ravel(),H.ravel())[0]+off
    P=np.c_[C0[0]+R*np.cos(T.ravel()*RAD),C0[1]+R*np.sin(T.ravel()*RAD),H.ravel()]
    i,j=np.meshgrid(np.arange(nt),np.arange(nz-1),indexing="ij"); i2=(i+1)%nt
    a,b,c_,d=i*nz+j,i2*nz+j,i2*nz+j+1,i*nz+j+1
    t=np.r_[np.c_[a.ravel(),b.ravel(),c_.ravel()],np.c_[a.ravel(),c_.ravel(),d.ravel()]]
    return Mesh(pt(F_leg,P),t,1,name="g",colour="white",zone="thigh",link="",ref="")
def best(c,quiet=True,out=None,reach=3.0):
    P=score.paint(ring_mesh(c),reach=reach); r=score.run(P,"thigh",quiet=quiet,out=out); return r,P
def line(r): return "MEAN sil %.1f col %.1f | "%(100*r["mean"]["sil"],100*r["mean"]["colour"])+" ".join(f"{v}:{100*o['sil']:.1f}/{100*o['colour']:.1f}" for v,o in r["views"].items())
if __name__=="__main__":
    base=list(SIL)
    for lab_,top,lt,wst in (("top .1",.1,.12,.6),("top .3",.3,.12,.6),("top 1",1,.12,.6),("top .1 smooth",.1,.4,.6),("top .3 smooth",.3,.4,.6),("top .3 stiff",.3,1.0,.6)):
        SIL.clear()
        for v,P,off,w,n in base:
            if v in("full_L","close_L") and n in("hip_shell_u","thigh_shell_outer"):
                o,d=leg_rays(v,P); t=-((o[:2]-C0)@d[:,:2].T)/(d[:,:2]**2).sum(1); z=o[2]+d[:,2]*t
                k=z>92
                if k.any(): SIL.append((v,P[k],off,w*top,n))
                if (~k).any(): SIL.append((v,P[~k],off,w,n))
            else: SIL.append((v,P,off,w,n))
        c,rep=solve(lt=lt,lz=lt,ltz=lt*.8,wst=wst,verbose=False)
        r,P=best(c); print(lab_,line(r),flush=True)
        np.save(f"{S}/c_{lab_.replace(' ','_')}.npy",c); sections(c,f"{S}/sec_{lab_.replace(' ','_')}.png")
