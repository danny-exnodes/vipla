import sys;sys.argv=[sys.argv[0]]+sys.argv[1:]
sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build");import zone_pelvis as zp, score_pelvis as sp, kit, numpy as np
from collections import Counter
from PIL import Image
O="D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/out-armour/"
LL,pt=zp.leg_meshes();M={**kit.load(O+"stl"),**zp.frame_meshes(),"paint":pt}; leg=[m for n,m in LL.items() if n not in M and m.v[:,2].max()>150]
ms=list(M.values())
for v in("full","side2","back"):
    x0,y0,x1,y1=box=sp.REF["window"][v];R,C=(np.array(Image.open(sp.HERE/f"{n}-{v}.png")).astype(int)[y0:y1,x0:x1] for n in("part","class"))
    cls,lab=sp.render(ms,leg,v,"view",box);own=(R>0)&(R<200);il=lab==2000;mine=(lab>0)&~il;area=(own&~il)|(mine&((R==0)|(R==200)));q=np.where(C==255,0,C);bad=area&(q!=cls)
    nm=lambda i:"nothing" if i==0 else "LEG" if i in(200,2000) else sp.NAME[i] if i in sp.NAME else ms[i-1000].name
    c=Counter(zip(R[bad].tolist(),lab[bad].tolist()));s=sp.S_[v]**2;tot=area.sum()/s
    print(v,"area",round(tot),"bad",round(bad.sum()/s));[print("   %5.1f want %-14s got %s"%(n/s,nm(a),nm(b))) for (a,b),n in c.most_common(14)]
im=Image.open(O+"score.png");im.crop((0,16,1710,466)).resize((2565,675),0).save("c1.png")

for n,m in kit.load(O+"stl").items():
    b=m.tm().split(only_watertight=False)
    if len(b)>1: print(n,[(round(q.volume,1),q.bounds.round(0).tolist()) for q in sorted(b,key=lambda q:-q.volume)[:5]])
