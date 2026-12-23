"""Sơ đồ bố trí servo giai đoạn 1 (gắn giá đỡ) trên bóng concept, nhìn trước và nhìn bên phải. Vị trí khớp lấy từ joints.json; gối dời theo đề xuất."""
import json,numpy as np,trimesh,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Rectangle,Polygon as MP
from matplotlib.collections import PolyCollection
plt.rcParams.update({"font.family":"Arial","font.size":9.5})
c=trimesh.load("docs/vipla/frames/VPII/concept.stl"); V=c.vertices[c.faces]
J={j["name"]:j for j in json.load(open("docs/vipla/frames/VPII/joints.json",encoding="utf-8"))["joints"]}
J["ua_yaw_R"]["pivot"]=[69,-21,361]   # ổ xoay dời lên sát vai
pv=lambda n:np.array(J[n]["pivot"])
SV=[("hip_roll_R","1 hông dạng"),("hip_pitch_R","2 hông gập"),("waist_yaw","5 eo xoay"),("crunch","6 gập ngực"),("neck_yaw","7 cổ xoay"),("neck_pitch","8 cổ gập"),("sh_pitch_R","9 vai trước-sau"),("sh_roll_R","10 vai dạng")]
PA=[("ankle_pitch_R","cổ chân gập"),("ankle_roll_R","cổ chân nghiêng"),("wrist_R","cổ tay"),("ua_yaw_R","xoay bắp tay")]
fig,axs=plt.subplots(1,2,figsize=(15,9.6),gridspec_kw=dict(width_ratios=[490,365]))
for k,ax in enumerate(axs):
    H=0 if k==0 else 1
    ax.add_collection(PolyCollection(V[:,:,[H,2]],fc="#dfe5ea",ec="none"))
    P=lambda q:(q[H],q[2])
    def lab(q,t,col,side=1,dy=0):
        x,z=P(q); X=(178 if k==0 else 92)*side; ax.annotate(t,(x,z),(X,z+dy),color=col,va="center",ha="left" if side>0 else "right",arrowprops=dict(arrowstyle="-",color=col,lw=.7))
    hip,kn,an=pv("hip_pitch_R"),pv("knee_R"),pv("ankle_pitch_R"); K1=np.array([kn[0],7.2,152.5]);K3=K1-[0,0,16]; el,sh,wr=pv("elbow_R"),pv("sh_roll_R"),pv("wrist_R")
    lz=lambda t:wr+(el-wr)*t/98.; E4=np.array([66,-17,347.]); W5=np.array([92,-14,281.]); A6=np.array([49,-3,117.]); A7=np.array([52,-5,91.])
    mir=(1,-1) if k==0 else (1,)
    for m in mir:
        f=lambda q:np.array(q)*[m,1,1]
        for a,b in((hip,K1),(K1,K3),(K3,an),(sh,el),(el,wr)): ax.plot(*zip(P(f(a)),P(f(b))),c="#475569",lw=5,alpha=.55,solid_capstyle="round")
        ks=K1+(hip-K1)*.45-[0,5.8,0]; s=P(f(ks)); ax.add_patch(Rectangle((s[0]-(14 if k==0 else 11.6),s[1]-6),28 if k==0 else 23.2,12,fc="#dc2626",ec="k",alpha=.85))
        for q,(wx,wy,wz) in((E4,(24,23,8)),(W5,(16,22,25)),(A6,(25,23,12)),(A7,(25,16,22))): s=P(f(q)); ww=wx if k==0 else wy; ax.add_patch(Rectangle((s[0]-ww/2,s[1]-wz/2),ww,wz,fc="#f97316",ec="k",alpha=.85))
        for q in(K1,K3): ax.add_patch(Circle(P(f(q)),7,fc="#fbbf24",ec="k"))
        for dz in(5,-5): ax.add_patch(Circle(P(f(el+[0,0,dz])),4.5,fc="#fbbf24",ec="k"))
        for n,_ in PA: ax.add_patch(Circle(P(f(pv(n))),5,fc="white",ec="#475569",lw=2))
        if k==1: ax.add_patch(Rectangle((37,163),3.5,42,fc="#06b6d4",ec="k"))
        else: ax.add_patch(Rectangle((m*39-11,163),22,42,fc="#06b6d4",ec="k",alpha=.35))
        for n,_ in SV:
            if n.startswith(("hip","sh")): s=P(f(pv(n))); ax.add_patch(Rectangle((s[0]-8,s[1]-8),16,16,fc="#dc2626",ec="k",alpha=.85))
    for n,_ in SV:
        if not n.startswith(("hip","sh")): s=P(pv(n)); ax.add_patch(Rectangle((s[0]-8,s[1]-8),16,16,fc="#dc2626" if "neck" not in n else "#f97316",ec="k",alpha=.85))
    if k==0:
        for i,(n,t) in enumerate(SV): lab(pv(n),t,"#991b1b",1 if n[:2] in("hi","sh") else -1,dict(hip_roll_R=10,hip_pitch_R=0,sh_pitch_R=30,sh_roll_R=12,neck_pitch=6).get(n,0))
        lab(hip+(K1-hip)*.45,"3 servo gối (nằm trong đùi)","#991b1b"); lab(E4,"4 servo khuỷu (trong bắp tay)","#9a3412",1,0); lab(W5,"11 servo cổ tay","#9a3412",1,0); lab(A6,"12 servo cổ chân (trên)","#9a3412"); lab(A7,"13 servo cổ chân (dưới); hai servo phối hợp gập + nghiêng","#9a3412")
        lab(K1-[0,0,8],"gối hai trục","#92400e"); lab(el,"khuỷu hai trục","#92400e",1,-10)
        for n,t in PA[3:]: lab(pv(n),t+" (ổ xoay, không servo)","#475569",-1 if False else 1,dict(ua_yaw_R=6,ankle_roll_R=-6).get(n,0)-0)
    else:
        ax.add_patch(Rectangle((-95,244),92,9,fc="#64748b",ec="k",alpha=.8)); ax.add_patch(Rectangle((-104,-22),10,275,fc="#64748b",ec="k",alpha=.8)); ax.add_patch(Rectangle((-125,-34),190,12,fc="#64748b",ec="k"))
        ax.text(-122,265,"ống kim loại vào lưng chậu,\ndây bus + nguồn đi trong ống",color="#334155"); ax.text(-120,-48,"đế: nguồn, mạch điều khiển, cầu chì",color="#334155")
        lab(np.array([0,39,184]),"con trượt mang giáp đùi trước\n(không cần servo)","#0e7490"); lab(K1-[0,0,8],"khối gối: trục đùi (trên),\ntrục ống chân (dưới)","#92400e")
    ax.set(xlim=(-190,300) if k==0 else (-135,230),ylim=(-55,480),aspect="equal",title="Nhìn trước" if k==0 else "Nhìn bên phải (trước là bên phải ảnh)"); ax.axis("off")
fig.suptitle("Bố trí servo đề xuất, giai đoạn gắn giá đỡ: 22 servo. Đỏ: STS3032 · cam: servo nhỏ · vàng: khớp hai trục · trắng: tâm khớp cổ chân, cổ tay, ổ xoay bắp tay · xanh lơ: con trượt",fontsize=11)
fig.tight_layout(); fig.savefig("docs/R&D/figures/vpii-frame-study/servo-layout-phase1.png",dpi=100)
