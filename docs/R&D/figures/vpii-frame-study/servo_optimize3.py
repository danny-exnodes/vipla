"""Vòng 3: servo khuỷu tránh khối khuỷu hai trục; servo cổ tay cùng cẳng tay khi khuỷu cũng ở cẳng tay."""
import sys; sys.path.insert(0,"docs/R&D/figures/vpii-frame-study")
from servo_optimize import *
de=line_dist(EL,ae); dw=line_dist(WR,wa); Rb=frame(ae,0); BL=(np.array(EL),Rb,(18,22,18))   # khối khuỷu: 18 dọc trục, 22 dọc tay, 18 dày
for s in S:
    for W in(0.,1.5):
        print(f"\n{s}, thành {W}")
        for z0,z1 in((342,347),(342,350)):
            run(f"  khuỷu/bắp tay, nằm ngang, z {z0}-{z1}",("uarm2_R","uarm_R"),s,ae,lambda x:(x[:,2]>=z0)&(x[:,2]<=z1),rots=(75,90,105),avoid=BL,W=W)
        b=run("  khuỷu/cẳng tay",("farm_R",),s,ae,lambda x:(de(x)>=16)&(de(x)<=45),rots=range(0,180,30),avoid=BL,W=W)
        run("  cổ tay/cẳng tay khi khuỷu cũng ở đó",("farm_R",),s,wa,lambda x:(dw(x)>=8)&(dw(x)<=14),rots=range(0,180,30),avoid=(b[3],b[5],b[6]),W=W)
        run("  cổ tay/cẳng tay khi khuỷu ở bắp tay",("farm_R",),s,wa,lambda x:(dw(x)>=8)&(dw(x)<=14),rots=range(0,180,30),avoid=BL,W=W)
