"""Vẽ: (1) sơ đồ cơ cấu gối đo từ kit + đồ thị; (2) phương án gối hai trục cho VPII ở 0/45/90 độ, đúng tỉ lệ mm trên mặt cắt concept."""
import json,sys,numpy as np,matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Polygon as MP
from shapely.geometry import box,Point,Polygon
from shapely.affinity import rotate,translate
sys.path.insert(0,"docs/R&D/figures/vpii-frame-study"); import double_knee as K
OUT="docs/R&D/figures/vpii-frame-study/"
plt.rcParams.update({"font.family":"Arial","font.size":10})
R=lambda a:np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
def poly(ax,g,**k):
    for q in (g.geoms if hasattr(g,"geoms") else [g]):
        if q.geom_type=="Polygon" and q.area>1: ax.add_patch(MP(np.array(q.exterior.coords),closed=True,**k))
# ---------- 1. kit
m=json.load(open("docs/R&D/figures/owner-kit/measure_knee.json",encoding="utf-8")); L,d=1.76,1.30
fig,ax=plt.subplots(1,3,figsize=(16,5.6))
for a,(ph,t) in zip(ax[:2],((87,"Duỗi (đùi/khối 0°)"),(169,"Gập hết (đùi/khối 82°)"))):
    f=np.radians(ph); P1=np.zeros(2); P2=np.array([np.sin(f),np.cos(f)]); F=np.array([d,np.cos(f)+np.sqrt(L*L-(d-np.sin(f))**2)])
    a.add_patch(plt.Rectangle((-.45,.7),1.1,4),); a.patches[-1].set(fc="#f2d98a",ec="k"); a.text(.1,3.9,"lõi đùi\n(cố định)",ha="center")
    a.plot([d,d],[-.2,5],"k--",lw=.8); a.add_patch(plt.Rectangle((F[0]-.18,F[1]),.6,1.9,fc="#7fd3e6",ec="k")); a.text(F[0]+.55,F[1]+1,"con trượt\n+ giáp đùi trước",va="center")
    a.plot(*zip(P1,P2),"r",lw=5); a.plot(*zip(P2,F),"b",lw=5)
    for p,c,n,o in((P1,"r","P1 trục đùi–khối",(-.2,-.45)),(P2,"b","P2 chốt thanh kéo",(.15,-.35)),(F,"lime","F",(.12,-.05))): a.add_patch(Circle(p,.12,fc=c,ec="k",zorder=5)); a.text(p[0]+o[0],p[1]+o[1],n,ha="right" if n.startswith("P1") else "left")
    a.set(xlim=(-2.6,3.6),ylim=(-2,5.2),aspect="equal",title=t); a.axis("off")
a=ax[2]; r=m["rows"]; x=[q["thigh_block"]-r[0]["thigh_block"] for q in r]
a.plot(x,[q["F"] for q in r],"o",c="b",label="đo từ video (F)"); a.plot(x,[q["C"]-.77 for q in r],"^",c="c",label="tấm gân trước (dời gốc 0,77 e)")
xx=np.linspace(0,85,60); f=np.radians(xx+r[0]["thigh_block"]); a.plot(xx,np.cos(f)+np.sqrt(L*L-(d-np.sin(f))**2),"k-",label="mô hình tay quay – con trượt")
a.set(xlabel="góc đùi / khối gối (độ)",ylabel="vị trí con trượt dọc đùi, tính từ P1 (đơn vị e)",title=f"Sai lệch RMS {m['fit']['rms']:.2f} e"); a.legend(); a.grid(alpha=.3)
fig.suptitle("Cơ cấu trượt trong xương đùi của kit: e = khoảng cách P1–P2, thanh L ≈ 1,76 e, đường trượt cách P1 d ≈ 1,30 e",fontsize=13); fig.tight_layout(); fig.savefig(OUT+"kit-knee-mechanism.png",dpi=110)
# ---------- 2. VPII
p,dy,th=16,8,90; y=K.KY-dy; zm=K.KZ
T,S,_,_=K.keep(p,dy,0,th); P1=np.array([y,zm+p/2]); P3=np.array([y,zm-p/2])
e=12.; Ls,ds=1.76*e,1.3*e; HR=8.; SV=np.array([y-1,zm+p/2+32])      # trục ra servo
RS,RB=6.,9.; am=np.radians(22.5); SV[0]=y; LR=np.hypot(SV[1]-P1[1],RB-RS)
def fourbar(a):   # toạ độ trong hệ đùi
    B=P1+R(-(a-am))@np.array([-RB,0]); D=B-SV; n=np.hypot(*D); x=(RS**2-LR**2+n*n)/(2*n); h=np.sqrt(RS**2-x*x); u=D/n
    c=[SV+x*u+q*h*np.array([-u[1],u[0]]) for q in(1,-1)]; return B,min(c,key=lambda p:p[0])
def servo_angle(a): H=fourbar(a)[1]-SV; return np.degrees(np.arctan2(H[1],-H[0]))
aa=np.radians(np.linspace(0,45,91)); sa=np.array([servo_angle(q) for q in aa]); ratio=2*np.degrees(np.gradient(aa))/np.abs(np.gradient(sa))/1.0
print("servo quay",round(np.ptp(sa),1),"độ; mô-men servo / mô-men gối: min %.2f max %.2f (chưa ma sát)"%(1/( np.abs(np.gradient(sa))/np.degrees(np.gradient(aa))/2).max(),1/(np.abs(np.gradient(sa))/np.degrees(np.gradient(aa))/2).min()))
fig,axs=plt.subplots(1,3,figsize=(17,7.6)); lines=[]
for ax,g in zip(axs,(0,45,90)):
    a=np.radians(g/2); deg=g/2
    # hệ khối gối cố định; đùi quay -a quanh P1 (nghiêng về sau khi nhìn từ ống chân) -> cùng dấu với double_knee
    rt=lambda q,o=P1,s=1:(R(s*a)@(np.asarray(q)-o))+o
    tf=lambda G:rotate(G,deg,origin=tuple(P1)); sf=lambda G:rotate(G,-deg,origin=tuple(P3))
    poly(ax,tf(T),fc="#eef1f4",ec="#8a96a3",alpha=.9); poly(ax,sf(S),fc="#eef1f4",ec="#8a96a3",alpha=.9)
    # đĩa răng hai trục
    for c in(P1,P3): ax.add_patch(Circle(c,p/2,fc="#f0b429",ec="k",alpha=.85))
    poly(ax,box(y-7,zm-p/2-5,y+15,zm+p/2+5),fc="none",ec="#b45309",lw=2.2)
    # servo (12,1 x 23,2 mặt bên), trục ra cách mép 6 mm (giả định)
    sv=box(SV[0]-17.4,SV[1]-6.05,SV[0]+5.8,SV[1]+6.05); poly(ax,tf(sv),fc="#334155",ec="k",alpha=.9)
    # bốn khâu: tay servo 6 mm, tay khối 9 mm (giảm mô-men servo); thuận góc nhất ở giữa hành trình
    Bt,Ht=fourbar(a); B=rt(Bt); H=rt(Ht)
    ax.plot(*zip(P1,B),c="r",lw=4); ax.plot(*zip(rt(SV),H),c="r",lw=4); ax.plot(*zip(B,H),c="r",lw=3)
    # con trượt
    f0=np.radians(100); P2=P1+e*np.array([np.sin(f0),np.cos(f0)]); fr=f0+a
    s=e*np.cos(fr)+np.sqrt(Ls**2-(ds-e*np.sin(fr))**2); F=P1+np.array([ds,s]); lines.append(s)
    ax.plot(*zip(P2,rt(F)),c="b",lw=4); 
    pl=box(F[0]-2,F[1],F[0]+3,F[1]+30).union(box(F[0]+3,F[1]+6,y+34,F[1]+9)).union(box(F[0]+3,F[1]+22,y+34,F[1]+25)).union(box(y+33.5,F[1]-14,y+36,F[1]+34))
    poly(ax,tf(pl),fc="#22b8cf",ec="k",alpha=.9)
    for q in(P1,P3,P2,rt(F),B,H,rt(SV)): ax.add_patch(Circle(q,1.4,fc="w",ec="k",zorder=6))
    # chụp gối gắn trên khối
    r1,r2=29.5,32; an=np.radians(np.linspace(-46,46,30)); ax.add_patch(MP(np.vstack([np.c_[y+r2*np.cos(an),zm+r2*np.sin(an)*1.15],np.c_[y+r1*np.cos(an[::-1]),zm+r1*np.sin(an[::-1])*1.15]]),fc="#1e3a5f",ec="k",alpha=.9))
    ax.set(xlim=(-60,55),ylim=(82,216),aspect="equal",title=f"gập {g}°  (mỗi trục {deg:.0f}°)"); ax.grid(alpha=.2)
    ax.set_xlabel("sau  ←  Y (mm)  →  trước")
fig.suptitle(f"Phương án sơ bộ gối hai trục cho VPII, một servo: p = {p} mm, trục lùi {dy} mm, con trượt đi {lines[0]-lines[2]:.1f} mm\n"
 "vàng: hai cung răng ăn khớp · đỏ: tay servo 6 mm + thanh đẩy + tay khối 9 mm · xanh dương: thanh kéo · xanh lơ: con trượt mang giáp đùi trước · xanh đậm: chụp gối trên khối · xám đậm: servo gối",fontsize=11)
fig.tight_layout(); fig.savefig(OUT+"vpii-double-knee-concept.png",dpi=110); print([round(x,1) for x in lines])
