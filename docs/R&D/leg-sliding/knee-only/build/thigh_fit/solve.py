from data import *
from scipy.spatial import cKDTree
def dens(P,step=0.5):
    s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; g=np.arange(0,s[-1],step)
    return np.c_[np.interp(g,s,P[:,0]),np.interp(g,s,P[:,1])]
# stereo: (view A, points A, offset A, view B, points B, offset B, weight, name)
ST=[]
def pair(name,pid,nb,A,B,offA=0.,offB=0.,w=1.0,ca=None,cb=None):
    pa=seg(A,pid,nb,clip=ca); pb=seg(B,pid,nb,step=0.5,clip=cb)
    if len(pa) and len(pb): ST.append((A,pa,offA,B,pb,offB,w,name))
    else: print("no pair",name,A,B,len(pa),len(pb))
# front edge of the white shell: above the lower corner
frontR=lambda P:(P[:,1]>1150)&(P[:,1]<1375)&(P[:,0]>500)
frontL=lambda P:(P[:,1]<1385)
pair("front","thigh_shell_outer",["thigh_carbon_front"],"close_R","close_L",0,DC*0.8,1.0,frontR,frontL)
pair("front","thigh_shell_outer",["thigh_carbon_front"],"close_L","close_R",DC*0.8,0,1.0,lambda P:(P[:,1]<1385)&(P[:,1]>1100),lambda P:(P[:,0]>470)&(P[:,1]<1400))
pair("diag","thigh_shell_outer",["thigh_carbon_front"],"full_R","side2",0,0,1.0,lambda P:(P[:,1]>912)&(P[:,0]<510),lambda P:(P[:,1]>905))
pair("diag","thigh_shell_outer",["thigh_carbon_front"],"side2","full_R",0,0,1.0,lambda P:(P[:,1]>912),lambda P:(P[:,1]>900)&(P[:,0]<530))
pair("grooveF","hip_shell_u",["thigh_shell_outer"],"close_R","side2",0,0,1.0,lambda P:(P[:,0]>405)&(P[:,1]<1110),lambda P:(P[:,1]<730))
pair("grooveB","hip_shell_u",["thigh_shell_outer"],"side2","close_R",0,0,1.0,lambda P:(P[:,1]>850)&(P[:,0]<598),lambda P:(P[:,1]>1180))
pair("topplate","hip_shell_u",["thigh_carbon_front"],"close_R","side2",0,0,1.0,lambda P:(P[:,0]>425),None)
pair("topplate","hip_shell_u",["thigh_carbon_front"],"side2","close_R",0,0,1.0,None,lambda P:(P[:,0]>415))
pair("well","hip_well",["hip_shell_u"],"side2","close_R",0,0,1.0)
pair("well","hip_well",["hip_shell_u"],"close_R","side2",0,0,1.0,lambda P:(P[:,0]<410)&(P[:,1]<1080))
RNG={"hip_shell_u":(-115,120),"thigh_shell_outer":(-115,125),"thigh_shell_inner":(100,260),"thigh_gold":(100,260),"thigh_carbon_front":(90,200),"thigh_carbon_rear":(100,260),"thigh_inner_black":(100,265)}
def solve(it=25,lt=0.05,lz=0.05,ltz=0.03,l3=0.0,verbose=True,c=None,wst=0.6,wsil=1.0,huber=0.6,extra=(),prior=0.01):
    if c is None: c=np.full(NT*NZ,27.0)
    Sm=smooth_ops(lt,lz,ltz)
    T3=third_ops(l3,l3); PW=sp.diags(np.full(NT*NZ,prior))
    for k in range(it):
        A=[];b=[]; rep=[]
        def rows(I,W,r,w,hub=huber):
            w=w*np.sqrt(np.minimum(1,hub/np.maximum(np.abs(r),1e-9)))
            n=len(r); A.append(sp.csr_matrix(((W*w[:,None]).ravel(),(np.repeat(np.arange(n),16),I.ravel())),(n,NT*NZ))); b.append(w*r)
        for v,P,off,w,n in SIL:
            o,d=leg_rays(v,P); f,I,W,Q=closest(c,o,d,off,RNG[n])
            rows(I,W,f,np.full(len(f),w*wsil*0.7)); rep.append((n,v,f,Q))
        if k>=6:
            for vA,PA,oa,vB,PB,ob,w,n in ST:
                X0,has=lift_c(c,vA,PA,oa); o,d=leg_rays(vA,PA)
                th,r=polar_of(X0); R,Rt,Rz,I,W=val(c,th,X0[:,2])
                er=np.c_[np.cos(th*RAD),np.sin(th*RAD),0*th]; et=np.c_[-np.sin(th*RAD),np.cos(th*RAD),0*th]
                g=er-et*(Rt/R)[:,None]; g[:,2]=-Rz
                gd=(g*d).sum(1); ok=has&(gd<-0.12)
                def proj(X): return leg_uv(vB,X+er*(ob-oa))
                u=proj(X0); t=cKDTree(PB); D,j=t.query(u); 
                ends=(j==0)|(j==len(PB)-1)
                nn=u-PB[j]; s=px_mm(vB,pt(F_leg,[0,0,50]))
                # normal of curve B
                tb=np.gradient(PB,axis=0); tb/=np.maximum(np.hypot(*tb.T),1e-9)[:,None]; nb_=np.c_[tb[:,1],-tb[:,0]][j]
                res=(nn*nb_).sum(1)/s
                along=np.abs((nn*tb[j]).sum(1))/s
                ok&=(along<1.5)&(np.abs(res)<12)
                du=(proj(X0+d*0.05)-u)/0.05
                dt=1/gd      # dX/dR = d/gd*1
                J=((du*nb_).sum(1)/s)*dt
                ok&=np.abs(J)<4
                if ok.sum()<3: rep.append((n+" ST",vA+">"+vB,np.zeros(0),X0)); continue
                rows(I[ok],W[ok]*J[ok,None],res[ok],np.full(ok.sum(),w*wst),1.0); rep.append((n+" ST",vA+">"+vB,res[ok],X0[ok]))
        for fn in extra:
            I,W,r,w=fn(c); rows(I,W,r,w); 
        # f = rho - R - off  -> df/dc = -W ; stereo res: d res/dc = J W (already), so flip sign for sil rows
        M=sp.vstack([*(a if a.shape[0] else a for a in A),Sm,T3,PW]).tocsr()
        # sign handling: rows for SIL have +W meaning -(df)
        rhs=np.r_[np.concatenate(b),-(Sm@c),-(T3@c),-(PW@(c-TPL))]
        ns=len(SIL); m0=sum(a.shape[0] for a in A[:ns]); m1=sum(a.shape[0] for a in A)
        sg=np.ones(M.shape[0]); sg[m0:m1]=1
        rhs2=rhs.copy(); rhs2[m0:m1]=-rhs[m0:m1]
        dc=spsolve((M.T@M+(1e-6 if k<2 else 0.02)*sp.eye(NT*NZ)).tocsc(),M.T@rhs2)
        st=min(1.0,4.0/max(np.abs(dc).max(),1e-9)) if k>1 else 1.0
        c=c+dc*(st if k<12 else st*0.6)
        if np.abs(dc).max()<0.01 and k>9: break
    if verbose:
        print("iterations",k+1,"last step",np.abs(dc).max().round(3))
        for n,v,f,Q in rep:
            if len(f): print(f"  {n:22s} {v:16s} n {len(f):4d} mean|r| {np.abs(f).mean():.2f} p95 {np.percentile(np.abs(f),95):.2f} max {np.abs(f).max():.2f}  z {Q[:,2].min():.0f}..{Q[:,2].max():.0f}  th {np.degrees(np.arctan2(Q[:,1]-C0[1],Q[:,0]-C0[0])).min():.0f}..{np.degrees(np.arctan2(Q[:,1]-C0[1],Q[:,0]-C0[0])).max():.0f}")
            else: print("  ",n,v,"none")
    return c,rep
zc=ZL+(np.arange(NZ)-1)*hz; tc=(np.arange(NT))*ht
TPL=np.array([[np.interp(z,[-14,0,20,60,90,128],[14,19,25,29,28,22]) for z in zc] for t in tc]).ravel()
def sections(c,path,zs=(0,10,20,30,40,50,60,70,80,90,100,110,118)):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    f,ax=plt.subplots(1,3,figsize=(21,8)); th=np.linspace(-180,180,361)
    for i,z in enumerate(zs):
        R=val(c,th,np.full(361,z))[0]; ax[0].plot(C0[0]+R*np.cos(th*RAD),C0[1]+R*np.sin(th*RAD),color=plt.cm.turbo(i/len(zs)),label=str(z))
    ax[0].set_aspect("equal"); ax[0].legend(); ax[0].grid(); ax[0].set_xlabel("w outer"); ax[0].set_ylabel("y front")
    z=np.linspace(-10,124,200)
    for t in range(-180,180,20): ax[1].plot(val(c,np.full(200,t),z)[0],z,color=plt.cm.hsv((t+180)/360),label=str(t))
    ax[1].legend(); ax[1].grid()
    T,Zz=np.meshgrid(th,z); m=ax[2].pcolormesh(T,Zz,val(c,T.ravel(),Zz.ravel())[0].reshape(T.shape),cmap="viridis"); plt.colorbar(m); ax[2].grid()
    plt.tight_layout(); plt.savefig(path,dpi=70); plt.close()
if __name__=="__main__":
    c,rep=solve(lt=0.12,lz=0.12,ltz=0.1)
    np.save(S+"/c0.npy",c); sections(c,S+"/sec0.png")
