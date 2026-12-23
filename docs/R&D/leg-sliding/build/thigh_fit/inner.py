from two import *
RIMO=-1.3
def fit_outer2(top=.12,lt=.35,l3=0.0,verbose=True,it=30,rim=.6,**k):
    L=outer_data(top); outer_stereo()
    P=segi("side2","thigh_carbon_front",["IGN"],lambda P:(P[:,1]<668)&(P[:,0]<592)); L.append(("side2",P,RIMO,rim,"rim"))
    sv.SIL[:]=L; sv.RNG.clear(); sv.RNG.update({"hip_shell_u":(-120,125),"thigh_shell_outer":(-120,125),"crest":(70,135),"rim":(0,130)})
    return solve(it=it,lt=lt,lz=lt,ltz=lt*.8,l3=l3,verbose=verbose,**k)
def tz(P): 
    th,r=polar_of(P); return th,P[:,2]
def fit_inner(co,lt=.3,verbose=True,it=30,**k):
    L=[]
    def A(v,pid,off,lab_=["bg"],w=1.0,clip=None):
        P=segi(v,pid,lab_,clip)
        if len(P): L.append((v,P,off,w*wv[v],pid))
        else: print("empty",v,pid,lab_)
    for v in("full_R","close_R"):
        A(v,"thigh_shell_inner",0.0); A(v,"thigh_carbon_front",DC); A(v,"thigh_carbon_front",DC,["IGN"],.5,(lambda P:(P[:,1]>700)&(P[:,0]>560)) if v=="full_R" else (lambda P:(P[:,1]>1100)&(P[:,0]>560)))
    for v in("back_L","back_R","full_L","close_L"): A(v,"thigh_shell_inner",0.0); A(v,"thigh_carbon_rear",DC)
    for v in("back_L","back_R"): A(v,"thigh_inner_black",DC-.3)
    A("side2","thigh_carbon_front",DC)
    sv.SIL[:]=L; sv.ST.clear(); sv.RNG.clear(); sv.RNG.update({"thigh_shell_inner":(95,265),"thigh_carbon_front":(80,205),"thigh_carbon_rear":(95,265),"thigh_inner_black":(95,265)})
    # tie to the outer skin: at the foot of the front flank, along the rear edge and seam, and (weakly) everywhere underneath
    ties=[]
    P=segi("close_L","thigh_shell_outer",T5,lambda P:P[:,1]<1385); X,h=lift_c(co,"close_L",P,0.0); ties.append((X[h],-0.0,0.5))
    P=segi("full_R","thigh_shell_outer",T5,lambda P:(P[:,1]>905)&(P[:,0]<520)); X,h=lift_c(co,"full_R",P,0.0); ties.append((X[h],0,0.7))
    for v in("back_L","back_R"):
        P=segi(v,"thigh_shell_outer",["thigh_carbon_rear","thigh_shell_inner","thigh_carbon_front"]); X,h=lift_c(co,v,P,0.0); ties.append((X[h],0.0,.6))
    th,z=[q.ravel() for q in np.meshgrid(np.arange(-85,80,10.),np.arange(-10,122,6.))]
    def tie(c):
        I,W,r,w=[],[],[],[]
        for X,off,ww in ties:
            t,zz=tz(X); a=val(c,t,zz); b=val(co,t,zz)[0]+off
            q=np.sqrt(1+(val(co,t,zz)[1]/val(co,t,zz)[0])**2)
            I.append(a[3]);W.append(a[4]/q[:,None]);r.append((a[0]-b)/q);w.append(np.full(len(t),ww))
        a=val(c,th,z); I.append(a[3]);W.append(a[4]);r.append(a[0]-val(co,th,z)[0]);w.append(np.full(len(th),.15))
        return np.concatenate(I),np.concatenate(W),np.concatenate(r),np.concatenate(w)
    return (*solve(it=it,lt=lt,lz=lt,ltz=lt*.8,verbose=verbose,extra=(tie,),**k),tie)
if __name__=="__main__":
    co,_=fit_outer2(); np.save(S+"/co.npy",co); hullsec.plot(co,S+"/hullsec_o.png")
    ci,_,tie=fit_inner(co); np.save(S+"/ci.npy",ci)
    I,W,r,w=tie(ci); print("ties mean",np.abs(r[w>.2]).mean(),np.percentile(np.abs(r[w>.2]),95))
    hullsec.plot(ci,S+"/hullsec_i.png")
