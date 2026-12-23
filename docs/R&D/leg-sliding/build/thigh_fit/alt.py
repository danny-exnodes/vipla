from inner import *
def tie_rows(X_or_grid,c_to,wt,off=0.0):
    th,z=X_or_grid
    def f(c):
        a=val(c,th,z); b=val(c_to,th,z)[0]+off; q=np.sqrt(1+(val(c_to,th,z)[1]/val(c_to,th,z)[0])**2)
        return a[3],a[4]/q[:,None],(a[0]-b)/q,np.full(len(th),wt)
    return f
def grid(t0,t1,z0,z1,dt=8.,dz=5.): return [q.ravel() for q in np.meshgrid(np.arange(t0,t1+.1,dt),np.arange(z0,z1+.1,dz))]
def outer(ci=None,c=None,top=.12,lt=.35,rim=.6,wc=1.0,sfront=1.0,it=40,verbose=False,rear=.5,l3=0.,flankw=.25):
    L=outer_data(top,wc); outer_stereo()
    L=[(v,P,o,w*(sfront if (v=="side2" and n=="thigh_shell_outer" and P[:,0].max()<510) else 1),n) for v,P,o,w,n in L]
    P=segi("side2","thigh_carbon_front",["IGN"],lambda P:(P[:,1]<668)&(P[:,0]<592)&(P[:,0]>500)); L.append(("side2",P,RIMO,rim,"rim"))
    sv.SIL[:]=L; sv.RNG.clear(); sv.RNG.update({"hip_shell_u":(-120,125),"thigh_shell_outer":(-120,125),"crest":(70,135),"rim":(10,110)})
    ex=[]
    if ci is not None: ex.append(tie_rows(grid(-150,-85,-6,96),ci,rear)); ex.append(tie_rows(grid(140,205,-6,120),ci,.03,-8))
    return solve(it=it,lt=lt,lz=lt,ltz=lt*.8,l3=l3,verbose=verbose,extra=ex,c=None if c is None else c.copy())
def inner(co,c=None,rear=True,lt=.3,it=30,verbose=False,flank=0.0):
    L=[]
    def A(v,pid,off,lab_=["bg"],w=1.0,clip=None):
        P=segi(v,pid,lab_,clip); L.append((v,P,off,w*wv[v],pid))
    for v in("full_R","close_R"):
        A(v,"thigh_shell_inner",0.0); A(v,"thigh_carbon_front",DC); A(v,"thigh_carbon_front",DC,["IGN"],.5,(lambda P:(P[:,1]>700)&(P[:,0]>560)) if v=="full_R" else (lambda P:(P[:,1]>1100)&(P[:,0]>560)))
    for v in("back_L","back_R","full_L","close_L"): A(v,"thigh_shell_inner",0.0); A(v,"thigh_carbon_rear",DC)
    for v in("back_L","back_R"): A(v,"thigh_inner_black",DC-.3)
    A("side2","thigh_carbon_front",DC,clip=lambda P:P[:,1]>900); A("side2","thigh_shell_outer",0.0,clip=lambda P:P[:,0]>600)
    sv.SIL[:]=L; sv.ST.clear(); sv.RNG.clear(); sv.RNG.update({"thigh_shell_inner":(95,265),"thigh_carbon_front":(80,205),"thigh_carbon_rear":(95,265),"thigh_inner_black":(95,265),"thigh_shell_outer":(200,320)})
    ex=[]
    X,h=lift_c(co,"close_L",segi("close_L","thigh_shell_outer",T5,lambda P:P[:,1]<1385),0.0); ex.append(tie_rows(tz(X[h]),co,.5,flank))
    X,h=lift_c(co,"full_R",segi("full_R","thigh_shell_outer",T5,lambda P:(P[:,1]>905)&(P[:,0]<520)),0.0); ex.append(tie_rows(tz(X[h]),co,.7))
    ex.append(tie_rows(grid(-70,70,-10,120),co,.15)); 
    if rear: ex.append(tie_rows(grid(-125,-80,-6,96),co,.4))
    return solve(it=it,lt=lt,lz=lt,ltz=lt*.8,verbose=verbose,extra=ex,c=None if c is None else c.copy())
def rows(rep):
    for n,v,f,Q in rep:
        if len(f): print(f"  {n:20s} {v:15s} n {len(f):4d} mean {np.abs(f).mean():.2f} p95 {np.percentile(np.abs(f),95):.2f} max {np.abs(f).max():.2f} z {Q[:,2].min():.0f}..{Q[:,2].max():.0f}")
def both(verbose=True,**k):
    co,_=outer(**k); ci,_=inner(co,rear=False); 
    for i in range(2):
        co,ro=outer(ci,co,it=25,**k); ci,ri=inner(co,ci,it=15)
    if verbose: rows(ro); print(" inner"); rows(ri)
    return co,ci
if __name__=="__main__":
    co,ci=both(); np.save(S+"/co.npy",co); np.save(S+"/ci.npy",ci)
    import alt; 
    SO=outer_data(.12); sv.SIL[:]=SO; hullsec.plot(co,S+"/hullsec_o.png"); hullsec.plot(ci,S+"/hullsec_i.png")
