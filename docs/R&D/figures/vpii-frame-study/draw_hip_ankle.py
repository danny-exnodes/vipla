"""Hình: cơ cấu hông của kit, quét đùi–chậu VPII theo vị trí trục, trượt giáp ống chân theo cổ chân. In thêm: bốn khâu gối khi servo hạ thấp."""
import numpy as np,trimesh,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Polygon as MP,Rectangle,FancyArrowPatch,Arc
from shapely.geometry import Polygon,box
from shapely.affinity import rotate
from shapely.ops import unary_union
plt.rcParams.update({"font.family":"Arial","font.size":10})
R=lambda a:np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
def poly(ax,g,**k):
    for q in(g.geoms if hasattr(g,"geoms") else [g]):
        if q.geom_type=="Polygon" and q.area>1: ax.add_patch(MP(np.array(q.exterior.coords),closed=True,**k))
for D in(30,34,42):
    for rs,rb in((6,9),(6,8.5),(5.5,9)):
        am=np.radians(22.5); L=np.hypot(D,rb-rs); th=[]
        aa=np.radians(np.linspace(0,45,91))
        for a in aa:
            B=R(-(a-am))@np.array([-rb,0]); d=B-np.array([0,D]); n=np.hypot(*d); x=(rs*rs-L*L+n*n)/(2*n); h=np.sqrt(max(rs*rs-x*x,0)); u=d/n
            H=min([x*u+q*h*np.array([-u[1],u[0]]) for q in(1,-1)],key=lambda p:p[0]); th.append(np.arctan2(H[1],-H[0]))
        r=2*np.gradient(aa)/np.abs(np.gradient(th)); print(f"tâm servo–trục {D}, tay {rs}:{rb}: servo quay {np.degrees(np.ptp(th)):.0f}°, mô-men servo/gối {r.min():.2f}-{r.max():.2f}")
fig,ax=plt.subplots(1,4,figsize=(19,6.4))
a=ax[0]; t=np.radians(np.linspace(215,325,40)); 
a.add_patch(MP(np.array([[-2.6,1.6],[2.6,1.6],[2.9,-.6],[1.5,-2.5],[-1.5,-2.5],[-2.9,-.6]]),fc="#cbd5e1",ec="k")); 
a.add_patch(MP(np.vstack([np.c_[2.05*np.cos(t),1+3.05*np.sin(t)*.95],np.c_[1.0*np.cos(t[::-1]),1+1.0*np.sin(t[::-1])]]),fc="white",ec="k"))
for an,al in((-28,.35),(28,1)):
    e=np.array([0,1.])+R(np.radians(an))@np.array([0,-1.9]); a.plot([0,e[0]],[1,e[1]],lw=22,c="#f59e0b",alpha=al,solid_capstyle="round"); a.add_patch(Circle(e,.62,fc="#fcd34d",ec="k",alpha=al)); a.add_patch(Circle(e,.36,fc="#1f2937",alpha=al))
a.add_patch(Circle((0,1),.18,fc="r",ec="k",zorder=5)); a.annotate("",(1.7,-1.35),(-1.7,-1.35),arrowprops=dict(arrowstyle="<->",color="r",lw=2)); a.text(0,1.75,"trục tay lắc (cố định trong chậu)",ha="center"); a.text(0,-3.0,"lỗ nhận chốt đùi (trục hông gập) trượt theo cung",ha="center"); a.text(1.9,-2.2,"trước →")
a.set(xlim=(-4,4.2),ylim=(-3.6,2.6),aspect="equal",title="Hông kit: trục gập nằm trên tay lắc"); a.axis("off")
c=trimesh.load("docs/vipla/frames/VPII/concept.stl"); s=c.section(plane_origin=[34,0,0],plane_normal=[1,0,0]); G=max((Polygon(q[:,1:3]).buffer(0) for q in s.discrete if len(q)>3),key=lambda q:q.area).intersection(box(-60,165,80,285))
for a,(y,z,t) in zip(ax[1:3],((7.6,220.5,"VPII: trục hông hiện tại"),(15,228,"VPII: trục tiến 7 mm, cao thêm 8 mm"))):
    up=box(-300,z,300,500);T=G.difference(up);Pv=G.intersection(up);ov=unary_union([rotate(T,q,origin=(y,z)) for q in range(0,71,2)]).intersection(Pv)
    poly(a,Pv,fc="#e2e8f0",ec="#64748b"); poly(a,T,fc="#f1f5f9",ec="#94a3b8",ls="--"); poly(a,rotate(T,70,origin=(y,z)),fc="#bae6fd",ec="#0284c7",alpha=.7); poly(a,ov,fc="#ef4444",ec="r",alpha=.55)
    a.add_patch(Circle((y,z),2.5,fc="#fbbf24",ec="k",zorder=6)); a.set(xlim=(-60,95),ylim=(160,290),aspect="equal",title=f"{t}\ngiáp chậu phải nhường {100*ov.area/Pv.area:.0f} % mặt cắt khi nâng 70°",xlabel="sau ← Y (mm) → trước"); a.grid(alpha=.2)
a=ax[3]
for k,(g,ti) in enumerate(((-25,"mũi chân chúc xuống"),(25,"mũi chân ngước lên"))):
    o=np.array([k*5.2,0]); q=R(np.radians(g)); P=o+q@np.array([1.15,0]); f=np.array([[-1,-.4],[-1,-1.3],[3,-1.3],[3,-.9],[1.2,-.4]]); a.add_patch(MP(o+f@q.T,fc="#93c5fd",ec="k"))
    a.add_patch(Rectangle(o+[-.55,.2],.9,4.6,fc="#fcd34d",ec="k")); Q=np.array([o[0]+1.15,P[1]+1.9]); a.plot(*zip(P,Q),c="b",lw=4); a.add_patch(Rectangle(Q-[.15,0],.5,2.6,fc="#7fd3e6",ec="k")); a.plot(*zip(o,P),c="r",lw=4)
    for p in(o,P,Q): a.add_patch(Circle(p,.16,fc="w",ec="k",zorder=6))
    a.annotate("",(Q[0]+.75,3.0-(.7 if k==0 else -.7)),(Q[0]+.75,3.0),arrowprops=dict(arrowstyle="->",color="r",lw=2.5)); a.text(o[0]+.3,-3.0,ti,ha="center")
a.set(xlim=(-2,9.2),ylim=(-3.4,5.6),aspect="equal",title="Giáp trước ống chân trượt theo cổ chân\n(sơ đồ suy ra từ ảnh)"); a.axis("off")
fig.tight_layout(); fig.savefig("docs/R&D/figures/vpii-frame-study/hip-ankle-mechanisms.png",dpi=105)
