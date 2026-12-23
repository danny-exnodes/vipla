"""Vòng 2: hai servo cổ chân cùng trong ống chân (cổ chân hai thanh đẩy) và servo khuỷu trong bắp tay khi giới hạn độ cao (chừa ổ xoay và servo vai)."""
import sys; sys.path.insert(0,"docs/R&D/figures/vpii-frame-study")
from servo_optimize import *
da=line_dist(AN,al); de=line_dist(EL,ae)
for s in S:
    for W in(0.,1.5):
        for lo in(25,34):
            print(f"\n{s}, thành {W}, trục ra cách trục cổ chân từ {lo} mm")
            a=run("  cổ chân A",("shin_R",),s,al,lambda x:(da(x)>=lo)&(da(x)<=46),rots=range(0,180,30),W=W)
            b=run("  cổ chân B",("shin_R",),s,al,lambda x:(da(x)>=lo)&(da(x)<=80),rots=range(0,180,30),avoid=(a[3],a[5],a[6]),W=W) if a else None
        for zt in(342,345,348):
            run(f"  khuỷu trong bắp tay, trục ra z<={zt}",("uarm2_R","uarm_R"),s,ae,lambda x:(de(x)>=13)&(x[:,2]<=zt),rots=(0,15,165),W=W)
