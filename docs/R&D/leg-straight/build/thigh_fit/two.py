from loop import *
import solve as sv
def segi(v,pid,labels,clip=None,step=2.0,trim=2,off=3.0):
    out=[]; lab_=[0 if l=="bg" else 255 if l=="IGN" else PARTS[l]["index"] for l in labels]
    for q,l in border(v,pid,off,step):
        ok=np.isin(l,lab_)&(clip(q) if clip else True)
        for a,b,c in runs(ok.astype(int)):
            if c and b-a>2*trim+1: out.append(q[a+trim:b-trim])
    return np.concatenate(out) if out else np.zeros((0,2))
def zof(v,P):
    o,d=leg_rays(v,P); t=-((o[:2]-C0)@d[:,:2].T)/(d[:,:2]**2).sum(1); return o[2]+d[:,2]*t
T5=["thigh_carbon_front"]
def outer_data(top=0.3,wR=1.0):
    L=[]
    A=lambda v,pid,lab_,w=1.0,clip=None,n=None: (lambda P: L.append((v,P,0.0,w*wv[v],n or pid)) if len(P) else print("empty",v,pid))(segi(v,pid,lab_,clip))
    A("full_R","hip_shell_u",["bg"]);A("close_R","hip_shell_u",["bg"]);A("full_R","thigh_shell_outer",["bg"]);A("close_R","thigh_shell_outer",["bg"])
    A("side2","thigh_shell_outer",["bg"]); A("side2","thigh_shell_outer",["IGN"],1.0,lambda P:(P[:,0]<505)&(P[:,1]<745))
    A("side2","thigh_shell_outer",T5,0.7,lambda P:(P[:,0]>640)&(P[:,1]<735))   # rear lip at the top
    for v in("back_L","back_R"): A(v,"hip_shell_u",["bg"]);A(v,"thigh_shell_outer",["bg"],1.0,lambda P:(P[:,1]<900))
    for v,s in(("full_L",1),("close_L",1)):
        for pid in("hip_shell_u","thigh_shell_outer"):
            P=segi(v,pid,["bg"]); z=zof(v,P); k=z>93; P=P[z>8]; k=k[z>8]
            if k.any(): L.append((v,P[k],0.0,top,pid))
            if (~k).any(): L.append((v,P[~k],0.0,1.0,pid))
    # right border of the shell in the right-leg view: crest of the front nose
    A("close_R","thigh_shell_outer",T5,wR,lambda P:(P[:,1]<1380)&(P[:,1]>1085)&(P[:,0]>480),"crest")
    A("full_R","thigh_shell_outer",T5,wR,lambda P:(P[:,1]>860)&(P[:,1]<893)&(P[:,0]>500),"crest")
    return L
def outer_stereo():
    sv.ST.clear()
    pr=sv.pair
    pr("diag","thigh_shell_outer",T5,"full_R","side2",0,0,1.0,lambda P:(P[:,1]>912)&(P[:,0]<505),lambda P:(P[:,1]>905))
    pr("diag","thigh_shell_outer",T5,"side2","full_R",0,0,1.0,lambda P:(P[:,1]>918),lambda P:(P[:,1]>900)&(P[:,0]<530))
    pr("grooveF","hip_shell_u",["thigh_shell_outer"],"close_R","side2",0,0,1.0,lambda P:(P[:,0]>405)&(P[:,1]<1110),lambda P:(P[:,1]<730))
    pr("grooveB","hip_shell_u",["thigh_shell_outer"],"side2","close_R",0,0,1.0,lambda P:(P[:,1]>850)&(P[:,0]<598),lambda P:(P[:,1]>1180))
    pr("topplate","hip_shell_u",T5,"close_R","side2",0,0,1.0,lambda P:(P[:,0]>425),None)
    pr("topplate","hip_shell_u",T5,"side2","close_R",0,0,1.0,None,lambda P:(P[:,0]>415))
    pr("well","hip_well",["hip_shell_u"],"side2","close_R",0,0,1.0)
def fit_outer(top=.3,lt=.3,lz=.3,ltz=.25,l3=0,verbose=True,it=30,**k):
    sv.SIL[:]=outer_data(top); outer_stereo()
    sv.RNG.clear(); sv.RNG.update({"hip_shell_u":(-120,125),"thigh_shell_outer":(-120,125),"crest":(70,200)})
    return solve(it=it,lt=lt,lz=lz,ltz=ltz,l3=l3,verbose=verbose,**k)
if __name__=="__main__":
    c,rep=fit_outer(); np.save(S+"/co.npy",c)
    hullsec.plot(c,S+"/hullsec_o.png")
