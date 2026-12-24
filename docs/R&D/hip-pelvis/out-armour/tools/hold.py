"""does each mounted part stay when pushed 0.35 mm in six directions? overlap in mm3 with its neighbours (0 = free that way)"""
exec(open("path.py").read().split("lift=lambda")[0])
obs0={**fr,**{k+"_R":mir(v) for k,v in A.items() if k not in cen}}
for n,q in A.items():
    o={**obs0,**{k:v for k,v in A.items() if k!=n}}
    if n in("buttock_shell","buttock_rim","hip_drum"): o={k:v for k,v in o.items() if not k.endswith("_R")}; ax=[fp.L[:3,0],fp.L[:3,1],fp.L[:3,2]]; nm="XFU"
    else: ax=np.eye(3); nm="xyz"
    r=[]
    for a,c in zip(ax,nm):
        for s in(1,-1):
            m=q.translate(tuple(np.array(a)*s*.35)); v={k:round((m^b).volume(),2) for k,b in o.items()}; v={k:x for k,x in v.items() if x>.02}; r.append(("+" if s>0 else "-")+c+" "+(max(v,key=v.get)+" "+str(max(v.values())) if v else "FREE"))
    print(n,r)
