"""Hông VPII: (A) servo gối đề xuất có chạm khâu hông (hipyoke) khi đùi nâng không; (B) vị trí trục hông gập ảnh hưởng phần giáp phải nhường thế nào.
Tham số 1: hipyoke_R.stl (bản git HEAD). Chỉ tính toán."""
import sys,json,numpy as np,trimesh
from shapely.geometry import Polygon,box
from shapely.affinity import rotate
from shapely.ops import unary_union
HIP=np.array([24.2,7.61,220.5]); K=np.array([46.97,7.19,152.5])
rx=lambda a:np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
# --- A
Y=trimesh.load(sys.argv[1]); P=np.vstack([Y.vertices,trimesh.sample.sample_surface(Y,40000,seed=1)[0]])
d=(HIP-K); n=np.linalg.norm(d); d/=n; x=np.array([.9935,.0181,.1124]); x-=x.dot(d)*d; x/=np.linalg.norm(x); y=np.cross(d,x); R=np.c_[x,y,d]
print(f"trục đùi {n:.0f} mm. Hộp servo gối 28,5 x 12,1 x 23,2; t = tâm hộp cách trục gối trên")
for vert,sz in(("trục đứng dọc đùi (23,2 dọc)",(28.5,12.1,23.2)),("nằm (12,1 dọc)",(28.5,23.2,12.1))):
    for t in(26,30,32,34,38,42,46):
        C=K+d*t+x*4+y*(-5.8 if vert.startswith("nằm") else 0); bad=[]; mn=99
        for a in range(-15,71,5):
            q=(P-HIP)@rx(np.radians(a))+HIP       # đưa khâu hông về hệ đùi khi đùi nâng a độ (x+ : đùi ra trước)
            l=np.abs((q-C)@R)-np.array(sz)/2; g=np.linalg.norm(np.maximum(l,0),axis=1).min(); mn=min(mn,g)
            if g<=.3: bad.append(a)
        print(f"  {vert}, t={t}: khe nhỏ nhất {mn:.1f} mm"+(f"; CHẠM ở {bad[0]}..{bad[-1]}°" if bad else ""))
# --- B
c=trimesh.load("docs/vipla/frames/VPII/concept.stl"); out=[]
s=c.section(plane_origin=[34,0,0],plane_normal=[1,0,0]); G=max((Polygon(q[:,1:3]).buffer(0) for q in s.discrete if len(q)>3),key=lambda q:q.area).intersection(box(-60,165,80,285))
print("\ntrục hông (lùi/tiến Y, cao Z) -> diện tích chậu bị đùi quét khi nâng 0..70° (mm2), phần trước / sau; khe sau mở (mm2)")
for yy,zz in((7.6,220.5),(7.6,228),(7.6,235),(15,220.5),(15,228),(20,228),(0,220.5),(15,235),(20,235)):
    up=box(-300,zz,300,500); T=G.difference(up); Pv=G.intersection(up)
    sw=unary_union([rotate(T,a,origin=(yy,zz)) for a in range(0,71,2)]); ov=sw.intersection(Pv)
    fr=ov.intersection(box(yy,0,300,500)).area; end=rotate(T,70,origin=(yy,zz)); gap=T.difference(end).intersection(box(-300,zz-25,yy,zz)).area
    print(f"  Y={yy:5} Z={zz:6}: {ov.area:5.0f}  trước {fr:5.0f} sau {ov.area-fr:4.0f}   mất {100*ov.area/Pv.area:4.1f} % chậu"); out.append(dict(y=yy,z=zz,overlap=round(ov.area),pct=round(100*ov.area/Pv.area,1)))
json.dump(out,open("docs/R&D/figures/vpii-frame-study/hip_study.json","w"))
