"""So gối một trục hiện tại của VPII với gối hai trục (p = khoảng cách hai trục), trên mặt cắt dọc của concept qua tâm gối.
Mỗi bên bị cắt vừa đủ để không vượt mặt phân giác của khối gối khi gập tới thmax; phần cắt = vành hở nhìn thấy khi đứng.
Chỉ tính toán, chạy từ gốc dự án."""
import numpy as np, trimesh, json
from shapely.geometry import Polygon, box
from shapely.affinity import rotate
from shapely.ops import unary_union
KY,KZ,KX=15.19,144.5,46.97
c=trimesh.load("docs/vipla/frames/VPII/concept.stl")
s=c.section(plane_origin=[KX,0,0],plane_normal=[1,0,0])
P=max((Polygon(d[:,1:3]).buffer(0) for d in s.discrete if len(d)>3),key=lambda q:q.area)
P=P.intersection(box(-80,95,80,195))      # 50 mm trên và dưới gối
A0=P.area
def keep(p,dy,dz,th):
    """dy>0: dời trục về phía sau (-Y). Gập gối: ống chân về phía sau."""
    y=KY-dy; zm=KZ+dz; a=th/2
    up=box(-200,zm,200,400); T=P.intersection(up); S=P.intersection(box(-200,-200,200,zm))
    for k in np.linspace(0,a,25):
        # đùi quay so với khối: mép sau đi xuống => trong hệ (y,z) quay +k (ngược kim đồng hồ: trước (+y) đi lên)
        T=T.intersection(rotate(up,-k,origin=(y,zm+p/2)))
        S=S.intersection(rotate(box(-200,-200,200,zm),k,origin=(y,zm-p/2)))
    return T,S,y,zm
def rear(T,S,zm):
    # khe mặt sau lúc đứng, đo dọc biên sau concept
    b=P.exterior; ys=[]
    gap=P.difference(unary_union([T,S]).buffer(.05))
    return gap.area, (gap.bounds[3]-gap.bounds[1]) if not gap.is_empty else 0
if __name__=="__main__":
    y0,_,y1,_=P.intersection(box(-80,KZ-1,80,KZ+1)).bounds
    print(f"concept tại gối: sau y={y0:.1f}, trước y={y1:.1f}; trục hiện tại cách mặt sau {KY-y0:.1f}, cách mặt trước {y1-KY:.1f} mm")
    out=[]
    print("p   dời sau  gập | khe sau khi đứng (mm) | diện tích mất % (vùng ±50 mm)")
    for th in(90,110,130):
        for p,dy in((0,0),(0,8),(12,0),(14,8),(16,8),(18,8),(16,10),(20,8)):
            T,S,y,zm=keep(p,dy,0,th); a,g=rear(T,S,zm); out.append(dict(p=p,dy=dy,th=th,gap=round(g,1),loss=round(100*a/A0,1)))
            print(f"{p:<4}{dy:<8}{th:<5}| {g:6.1f} | {100*a/A0:5.1f}")
    json.dump(out,open("docs/R&D/figures/vpii-frame-study/double_knee.json","w"),indent=0)
    print("con trượt: e, L=1,76e, d=1,30e; góc đùi/khối")
    F=lambda f,e:e*(np.cos(f)+np.sqrt(1.76**2-(1.3-np.sin(f))**2))
    for e in(8,10,12):
        for f0,a in((87,45),(87,55),(87,82),(70,45),(110,45),(110,55)):
            q=np.radians(np.linspace(f0,f0+a,50)); st=F(q[0],e)-F(q[-1],e); pr=np.degrees(np.arcsin(np.abs(1.3-np.sin(q))/1.76)).max()
            print(f" e={e} pha {f0}° quay {a}° -> hành trình {st:.1f} mm, góc thanh lớn nhất {pr:.0f}°")
