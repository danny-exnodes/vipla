from alt import *
import alt, json
KTOP=[(113,80),(107,84.6),(97,88.3),(87,92),(77,96.3),(68,101),(62,107.8),(50,115.3),(35,119.3),(15,120.8),(0,120.6),(-15,119.4),(-26,116),(-38,110),(-46,102.5),(-49.5,95),(-50.5,86),(-51,78)]
def dense(K,step=1.0):
    K=np.array(K,float); s=np.r_[0,np.cumsum(np.hypot(np.diff(K[:,0])*.47,np.diff(K[:,1])))]; g=np.arange(0,s[-1],step)
    return np.interp(g,s,K[:,0]),np.interp(g,s,K[:,1])
MH=np.linalg.inv(F_leg)@F_hip
def hip_shift(e): return -e*np.array([np.cos(66*RAD),np.sin(66*RAD),0.0])
def ring_rows(e,x=-0.1,r=15.6,wt=.6):
    """the outer skin passes through the rim circle of the hip cover"""
    a=np.arange(0,360,12)*RAD; P=np.c_[np.full(len(a),x),r*np.cos(a),r*np.sin(a)]@MH[:3,:3].T+MH[:3,3]+hip_shift(e)
    th,rr=polar_of(P)
    def f(c):
        v=val(c,th,P[:,2]); q=np.sqrt(1+(v[1]/v[0])**2+v[2]**2); return v[3],v[4]/q[:,None],(v[0]-rr)/q,np.full(len(a),wt)
    return f
def outer3(ci=None,c=None,top=.12,lt=.35,rim=.6,wc=1.0,sfront=1.0,sup=1.0,it=40,e=0.0,wring=.6,wtop=1.0,wwell=1.0,wback=1.0,wlip=.7,rear=.5):
    L=outer_data(top,wc); outer_stereo()
    L=[t for t in L if not (t[0]=="side2" and t[1][:,0].min()>640 and t[1][:,1].max()<740)]     # rear lip: stereo instead
    L=[(v,P,o,w*((sup if P[:,1].max()<746 else sfront) if (v=="side2" and n=="thigh_shell_outer" and P[:,0].max()<510) else 1),n) for v,P,o,w,n in L]
    P=segi("side2","thigh_carbon_front",["IGN"],lambda P:(P[:,1]<668)&(P[:,0]<592)&(P[:,0]>500)); L.append(("side2",P,RIMO,rim,"rim"))
    L=[(v,P,o,w*(wback if v.startswith('back') and n=='hip_shell_u' else 1),n) for v,P,o,w,n in L]
    # side2 outline of 44: the part below z 27 is the rear arch edge -> stereo
    L2=[]
    for v,P,o,w,n in L:
        if v=="side2" and n=="thigh_shell_outer" and P[:,0].max()>600: P=P[~((P[:,0]>600)&(P[:,1]>868))]
        L2.append((v,P,o,w,n))
    sv.SIL[:]=L2; sv.RNG.clear(); sv.RNG.update({"hip_shell_u":(-120,125),"thigh_shell_outer":(-120,125),"crest":(70,135),"rim":(10,110)})
    for i,t in enumerate(sv.ST):
        if t[-1] in("topplate","grooveF"): sv.ST[i]=(*t[:6],t[6]*wtop,t[7])
        if t[-1]=="well": sv.ST[i]=(*t[:6],t[6]*wwell,t[7])
    for v in("back_L","back_R"):
        a=segi(v,"thigh_shell_outer",["thigh_carbon_front","thigh_carbon_rear"],lambda P:(P[:,1]>625)&(P[:,1]<760)); b=segi("side2","thigh_shell_outer",T5,lambda P:(P[:,0]>640)&(P[:,1]<735),step=.5)
        sv.ST.append((v,a,0.,"side2",b,0.,wlip,"rearlip"))
        a=segi(v,"thigh_shell_outer",["knee_arch"]); b=segi("side2","thigh_shell_outer",["bg"],lambda P:(P[:,0]>620)&(P[:,1]>850),step=.5)
        sv.ST.append((v,a,0.,"side2",b,0.,wlip,"reararch"))
    ex=[ring_rows(e,wt=wring)]
    if ci is not None: ex+=[tie_rows(grid(-150,-85,-6,96),ci,rear),tie_rows(grid(140,205,-6,120),ci,.03,-8)]
    return solve(it=it,lt=lt,lz=lt,ltz=lt*.8,verbose=False,extra=ex,c=None if c is None else c.copy())
def inner3(co,c=None,rear=True,lt=.3,it=30,wrim=.5,wblack=.5):
    L=[]
    def A(v,pid,off,lab_=["bg"],w=1.0,clip=None):
        P=segi(v,pid,lab_,clip); L.append((v,P,off,w*wv[v],pid))
    for v in("full_R","close_R"):
        A(v,"thigh_shell_inner",0.0); A(v,"thigh_carbon_front",DC); 
        A(v,"thigh_carbon_front",DC,["IGN"],.5,(lambda P:(P[:,1]>772)&(P[:,0]>560)) if v=="full_R" else (lambda P:(P[:,1]>1200)&(P[:,0]>560)))
    for v in("back_L","back_R","full_L","close_L"): A(v,"thigh_shell_inner",0.0); A(v,"thigh_carbon_rear",DC)
    for v in("back_L","back_R"): A(v,"thigh_inner_black",DC-.3)
    A("close_L","thigh_inner_black",DC-.3,["IGN"],wblack,lambda P:(P[:,0]<616)&(P[:,1]>1140)); A("full_L","thigh_inner_black",DC-.3,["IGN"],wblack,lambda P:(P[:,0]<594)&(P[:,1]>742))
    A("side2","thigh_carbon_front",DC,clip=lambda P:P[:,1]>900); A("side2","thigh_shell_outer",0.0,clip=lambda P:(P[:,0]>600)&(P[:,1]<868))
    sv.SIL[:]=[t for t in L if len(t[1])]; sv.ST.clear(); sv.RNG.clear(); sv.RNG.update({"thigh_shell_inner":(95,265),"thigh_carbon_front":(80,205),"thigh_carbon_rear":(95,265),"thigh_inner_black":(95,265),"thigh_shell_outer":(200,320)})
    a=segi("close_L","thigh_carbon_front",["IGN"],lambda P:(P[:,1]>1085)&(P[:,1]<1185)&(P[:,0]<830)); b=segi("close_R","thigh_carbon_front",["IGN"],lambda P:(P[:,0]>535),step=.5)
    sv.ST.append(("close_L",a,DC,"close_R",b,DC,wrim,"rimedge"))
    ex=[]
    X,h=lift_c(co,"close_L",segi("close_L","thigh_shell_outer",T5,lambda P:P[:,1]<1385),0.0); ex.append(tie_rows(tz(X[h]),co,.5))
    X,h=lift_c(co,"full_R",segi("full_R","thigh_shell_outer",T5,lambda P:(P[:,1]>905)&(P[:,0]<520)),0.0); ex.append(tie_rows(tz(X[h]),co,.7))
    ex.append(tie_rows(grid(-70,70,-10,120),co,.15)); t,z=dense(KTOP); ex.append(tie_rows((t,z),co,.5)); ex.append(tie_rows((t+6*np.sign(t-5),z+1.),co,.25))
    if rear: ex.append(tie_rows(grid(-125,-80,-6,96),co,.4))
    return solve(it=it,lt=lt,lz=lt,ltz=lt*.8,verbose=False,extra=ex,c=None if c is None else c.copy())
def both3(lt_i=.3,wrim=.5,wblack=.5,n=3,verbose=False,**k):
    co,_=outer3(**k); ci,_=inner3(co,rear=False,lt=lt_i,wrim=wrim,wblack=wblack)
    for i in range(n):
        co,ro=outer3(ci,co,it=25,**k); ci,ri=inner3(co,ci,it=15,lt=lt_i,wrim=wrim,wblack=wblack)
    if verbose: rows(ro); print(" inner"); rows(ri)
    return co,ci
def dump(co,ci,e=0.0,path=str(HERE/"thigh_surface.json")):
    json.dump(dict(about="skins of the thigh: radius over (angle, height) as cubic B-spline coefficients, periodic in angle; fitted to the concept outlines, used by zone_thigh.py",c0=C0.tolist(),zl=ZL,zh=ZH,nz=NZ,nt=NT,
      hip_shift=[round(float(v),3) for v in hip_shift(e)],outer=[round(float(x),3) for x in co],inner=[round(float(x),3) for x in ci]),open(path,"w"))
if __name__=="__main__":
    co,ci=both3(verbose=True); np.save(S+"/co.npy",co); np.save(S+"/ci.npy",ci); dump(co,ci)
