"""Đĩa tròn gắn cứng trên khối gối: mép vỏ đùi và vòm ống chân phải tránh vùng đĩa quét; kiểm hai vỏ không chạm nhau 0..95 độ (nhìn ngang)."""
import numpy as np
from shapely.geometry import Polygon,Point
from shapely.affinity import rotate
from shapely.ops import unary_union
PU,PL,C=(-8,13),(-8,-13),(-8,0); A=np.linspace(0,47.5,40)
# gập gối: đùi quay +a quanh PU, ống chân quay -a quanh PL (trong hệ khối gối; y dương = trước, trục y vẽ ngang)
def swept(rd,P,s): return unary_union([rotate(Point(C).buffer(rd,64),-s*a,origin=P) for a in A])
LOW=[(25,21),(6,5.5),(1.5,8),(-3,13.6),(-9,17),(-16,17.6),(-22,16.8)]          # mép vỏ trắng đùi đề xuất
FSH=[(6,-33),(-2,-17),(-6,-16.4),(-12,-17),(-18,-18.2),(-22,-17.6),(-25,-15)]  # mép vỏ trắng ống chân đề xuất
def shells():
    T=Polygon(LOW+[(-29,24),(-29,75),(28,75),(27,40)]); S=Polygon(FSH+[(-33,-22),(-36,-40),(-30,-80),(0,-80),(3,-50)]); return T,S
if __name__=="__main__":
    T,S=shells()
    for rd in(10,10.5,11,11.5,12): print(f"bán kính đĩa {rd}: khe tới vỏ đùi {T.distance(swept(rd,PU,1)):.1f}, tới vòm ống chân {S.distance(swept(rd,PL,-1)):.1f} mm")
    for k in(0,45,70,80,90,95):
        d=rotate(T,k/2,origin=PU).distance(rotate(S,-k/2,origin=PL)); print(f"gập {k}: hai vỏ cách nhau {d:.1f} mm")
