"""Hình chồng nét: concept (side2, back) với chân hiện tại và phương án đề xuất, cùng hệ mm của leg2.py."""
import sys,glob,os,numpy as np,trimesh,matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Polygon as MP
from PIL import Image,ImageDraw
sys.path.insert(0,"docs/R&D/figures/leg-concept-match")
import solve_shin as S,try_shin as T,knee_disc as KD
plt.rcParams.update({"font.family":"Arial","font.size":10}); H="docs/R&D/figures/leg-concept-match/"
C="docs/vipla/armors/Tusker/concept/vipla_space_s7002_v07_e8001_"; s=3.34
def mask(names,ax,q=6):
    im=Image.new("L",(160*q,280*q)); d=ImageDraw.Draw(im)
    for n in names:
        for f in glob.glob(S.D+n+".stl"):
            m=trimesh.load(f); v=(m.vertices-S.K.c)@S.R.T
            for t in np.c_[(v[:,ax]+80)*q,(120-v[:,2])*q][m.faces]: d.polygon([tuple(p) for p in t],fill=255)
    return np.array(im)[::-1]>0
ARM=["thigh_*","shin_*","knee_*","ankle_*","foot_*"]
def cont(a,M,**k): a.contour(np.linspace(-80,80,M.shape[1]),np.linspace(-160,120,M.shape[0]),M.astype(float),levels=[.5],**k)
def bg(a,f,x0,y0,flip):
    im=np.array(Image.open(C+f).convert("RGB")).astype(float); im=np.clip(im*1.35,0,255).astype("uint8"); h,w=im.shape[:2]
    L,Rr=((x0-0)/s,(x0-w)/s) if flip<0 else ((0-x0)/s,(w-x0)/s); a.imshow(im,extent=(L,Rr,(y0-h)/s,y0/s),aspect="equal")
fig,ax=plt.subplots(1,3,figsize=(20,13)); x0=607-8*s
G=np.linspace(-97,-17,120); F,B,Hw,N=S.table(T.A,G)
for a,t in((ax[0],"1. Concept và chân hiện tại (đỏ), nhìn ngang phía ngoài"),(ax[1],"2. Concept và phương án đề xuất\nvàng: mép vỏ trắng · cam: chụp gối · xanh: đĩa khớp · x: hai trục gối")):
    bg(a,"side2.png",x0,975,-1); a.set(xlim=(56,-58),ylim=(-152,116),title=t,xlabel="y (mm): trước ← → sau",ylabel="z (mm)"); a.grid(alpha=.18)
cont(ax[0],mask(ARM,1),colors="red",linewidths=2.2); cont(ax[0],mask(["knee_guard"],1),colors="orange",linewidths=2)
a=ax[1]; Y=dict(c="#ffd400",lw=2.6)
a.plot(F,G,**Y); a.plot(B,G,**Y); a.plot(*zip(*KD.FSH),**Y); a.plot([F[-1],F[np.argmin(abs(G+33))]],[G[-1],-33],c="#ffd400",lw=1.2,ls=":")
hem=[(3,-95),(-5.5,-97),(-8.5,-94),(-10.5,-88),(-14,-83),(-20,-80.5),(-27,-82),(-32,-86),(-36.5,-90)]; a.plot(*zip(*hem),**Y)
thz=np.array([12,20,26,38,50,62,74,86,94]); tf=np.array([24.5,25,26.5,28.5,30,30.5,29.5,27,24]); tb=np.array([-22,-25,-27,-30.5,-30.5,-29,-31,-32,-30])
a.plot(tf[1:],thz[1:],**Y); a.plot(tb[1:],thz[1:],**Y); a.plot(*zip(*([(25,20)]+KD.LOW+[(-25,20)])),**Y)
cap=[(28.5,16),(31,14),(31,0),(29,-8),(25,-16),(19,-24),(14,-24),(9,-12),(12,-2),(17,2),(26.5,8)]; a.add_patch(MP(cap,fill=False,ec="#ff9d00",lw=2.8))
for c,r in(((-8,0),11.5),((-16.4,-102.7),9.8)): a.add_patch(Circle(c,r,fill=False,ec="#19e3ff",lw=2.8)); a.add_patch(Circle(c,r*.55,fill=False,ec="#19e3ff",lw=1.4))
a.add_patch(Circle((-7.3,78.1),11,fill=False,ec="#19e3ff",lw=2)); 
for p in((-8,13),(-8,-13)): a.plot(*p,"x",c="magenta",ms=9,mew=2.5)
foot=[(-33,-141),(-34,-125),(-29,-107)]; a.plot([36,36],[-150,-128],c="#ffd400",ls="--"); a.plot([-42,-42],[-150,-128],c="#ffd400",ls="--"); a.text(34,-150,"dài 78-82",color="#ffd400")

a=ax[2]; zc=S.Zc; a.plot(S.CF-S.CB,zc,"ko-",label="concept: bề sâu"); f,b,h,_=S.table(S.NOW,G); a.plot(f-b,G,"r",label="hiện tại: bề sâu"); a.plot(F-B,G,c="#d4a800",lw=3,label="bảng A: bề sâu"); f2,b2,h2,_=S.table(T.B,G); a.plot(f2-b2,G,c="green",lw=2,ls="--",label="bảng B (dời thanh đẩy): bề sâu")
a.plot(2*S.CH,zc,"ks--",mfc="w",label="concept: bề ngang"); a.plot(2*h,G,"r:",label="hiện tại: bề ngang"); a.plot(2*h2,G,"g:",label="bảng B: bề ngang")
a.set(xlim=(20,56),ylim=(-100,-15),xlabel="mm",title="3. Ống chân theo độ cao z"); a.grid(alpha=.3); a.legend()
fig.tight_layout(); fig.savefig(H+"overlay.png",dpi=85)
