from fit import *
DC=-1.65      # carbon surface below the white skin
W2=("hip_shell_u","thigh_shell_outer","thigh_shell_inner","thigh_gold")
def seg(v,pid,labels,step=2.0,off=3.0,trim=3,clip=None):
    """points of the outline of pid whose outside label is in labels"""
    out=[]
    lab_=[0 if l=="bg" else PARTS[l]["index"] for l in labels]
    for q,l in border(v,pid,off,step):
        ok=np.isin(l,lab_)
        for a,b,c in runs(ok.astype(int)):
            if c and b-a>2*trim+1: out.append(q[a+trim:b-trim])
    P=np.concatenate(out) if out else np.zeros((0,2))
    if clip is not None and len(P): P=P[clip(P)]
    return P
SIL=[]   # (view, px, offset, weight, name)
wv={"full_R":1.0,"full_L":1.0,"side2":1.0,"back_L":.7,"back_R":.7,"close_R":1.0,"close_L":1.0}
for v in ("full_R","full_L","side2","back_L","back_R","close_R","close_L"):
    for pid,off in [(p,0.0) for p in W2]+[("thigh_carbon_front",DC),("thigh_carbon_rear",DC),("thigh_inner_black",DC-0.3)]:
        if pid not in PARTS or v not in PARTS[pid]["views"]: continue
        P=seg(v,pid,["bg"])
        if len(P): SIL.append((v,P,off,wv[v],pid))
if __name__=="__main__":
    for v,P,off,w,n in SIL: print(v,n,len(P),P.min(0).round(),P.max(0).round())
