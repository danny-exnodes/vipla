import sys; sys.path.insert(0, sys.argv[2])
from rod import *
if __name__=="__main__":
    m=sys.argv[3]
    if m=="h":
        import rod
        # upper horn + rod before the yoke, then the yoke from the front
        rod.base[:]=[x for x in base if x!="servo_clamp_mid" and x not in [f"screw_clamp_{i}" for i in (3,4,5,6)]]
        print("upper horn+rod before the yoke:",horn("upper"))
        d=FL.F_leg[:3,:3]@np.array([0,1.,0]) if hasattr(FL,"F_leg") else __import__("kit").F_leg[:3,1]
        yo=["servo_clamp_mid"]; o=["ankle_rod_upper","ankle_horn_upper","screw_horn_upper","ankle_rod_lower","ankle_horn_lower","screw_horn_lower"]
        r=K["rods"]["ankle_rod_upper"];a0=np.array(r["ball_on_horn"]);w=[(0,)]
        for s in np.arange(.4,40,.4):
            w.append(max((round(vol(G["servo_clamp_mid"].translate((d*s).tolist()),G[x]),3),x,round(float(s),1)) for x in o))
        print("yoke in from the front, rods at rest:",max(w))
        for n in SH:
            st="ball_stud_up" if n=="upper" else "ball_stud_lo"
            print(n,"overlap with its ball by offset:",[(round(float(q),1),round(vol(G["ankle_rod_"+n].translate((ZF*SH[n][1]*q).tolist()),G[st]),3)) for q in np.arange(0,3.1,.4)])
    else:
        for z in map(float,sys.argv[4].split(",")): 
            for ph in (-15,0,15): print(foot((m,z,ph)),flush=True)
