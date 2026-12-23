from cuts import *
import cuts
if __name__=="__main__":
    init(); L=cuts._L; a,b="cup_liner_inn","knee_arch"; L._g[a]=(L.g(a)[0].simplify(0.02),*L.g(a)[1:]); L._g[b]=(L.g(b)[0].simplify(0.02),*L.g(b)[1:])
    res={}; acc={"a":mf.Manifold(),"b":mf.Manifold()}; t0=time.time()
    for v in [*np.arange(52,106,1.5),60,75,90,105]: pass
    for v in sorted({*np.arange(52,106,1.5),60.,75.,90.,105.}):
        if v>105: break
        T=L.mech.pose(knee=v)[0]; R=np.linalg.inv(T[L.body[a]])@T[L.body[b]]
        I=(L.g(a)[0]^L.g(b)[0].transform(R[:3])).simplify(0.01)
        if not I.is_empty():
            acc["a"]=(acc["a"]+I).simplify(0.01); acc["b"]=(acc["b"]+I.transform(np.linalg.inv(R)[:3])).simplify(0.01)
        if v in (60,75,90,105): res[int(v)]={a:{"raw":side(a,acc["a"]),"margin":None},b:{"raw":side(b,acc["b"]),"margin":None}}; print(v,acc["a"].num_tri(),round(time.time()-t0,1),flush=True)
    C=json.load(open(G/"cuts.json")); C["knee flex"]=[q for q in C["knee flex"] if (q["a"],q["b"])!=(a,b)]+[dict(a=a,b=b,at=res,note="1.5 deg steps, simplified by 0.02 mm; volume with margin not computed")]; json.dump(C,open(G/"cuts.json","w"))
