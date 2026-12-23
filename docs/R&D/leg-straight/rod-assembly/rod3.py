import sys; sys.path.insert(0, sys.argv[2])
from rod import *
if __name__=="__main__":
    n="upper"
    if sys.argv[3]=="h":     # yoke mounted; horn+rod put on with the horn turned by h, rod leaning l about two axes
        s,_=SH[n];j=K["joints"]["ankle_servo_upper_shaft"];c,ax=np.array(j["point"]),np.array(j["axis"]);r=K["rods"]["ankle_rod_upper"];a0,b0=np.array(r["ball_on_horn"]),np.array(r["ball_on_foot"])
        out=s.F[:3,:3]@np.array([0,0,1.]);out/=np.linalg.norm(out);side=np.cross(out,(b0-a0)/np.linalg.norm(b0-a0));R_="ankle_rod_upper";H="ankle_horn_upper";SC="screw_horn_upper"
        rest=base+["ankle_horn_lower","screw_horn_lower","ankle_rod_lower"]
        res=[]
        for h in map(float,sys.argv[4].split(",")):
            Rh=rot(ax,math.radians(h));a1=c+Rh@(a0-c)
            for t1 in (-24,-16,-8,0,8,16,24):
                for t2 in (-60,-40,-20,0,20,40,60):
                    R=rot(ax,math.radians(t2))@rot(side,math.radians(t1)); g=ap(G[R_],T(R,a0,a1)); hg=ap(G[H],T(Rh,c,c))
                    own=vol(g,hg)
                    w=(own,'own horn',0)
                    for d in (0,.5,1,1.5,2,3,4,5,6,8,10,13,17,22,30):
                        w=max(w,(*total(g.translate((out*d).tolist()),R_,rest),d))
                        if w[0]>.4: break
                    for d in (0,1,2,4,6,10):
                        w=max(w,max((vol(hg.translate((out*d).tolist()),G[o])-vol(G[H],G[o]),"HORN "+o,d) for o in rest)) if w[0]<=.4 else w
                    res.append((round(w[0],3),h,t1,t2,w[1],w[2]))
        res.sort(); print(res[:4])
    else:                    # foot end, how far off is needed, and the unit then leaving downwards past the parked rod
        n,z=sys.argv[3],float(sys.argv[4]);s,sg=SH[n];r=K["rods"]["ankle_rod_"+n];a0,b0=np.array(r["ball_on_horn"]),np.array(r["ball_on_foot"]);L=np.linalg.norm(b0-a0)
        j=K["joints"][f"ankle_servo_{n}_shaft"];c,ax=np.array(j["point"]),np.array(j["axis"]);stat=base+["ankle_horn_lower","ankle_horn_upper","shin_shell","calf_strip","ankle_core"]
        for off in (1.2,1.4,1.6,1.8,2.0):
            for ph in (-20,0,20):
                b=b0-[0,0,z]+ZF*sg*off
                hs=np.radians(np.arange(-70,71,.05)); f=[abs(np.linalg.norm(c+rot(ax,h)@(a0-c)-b)-L) for h in hs]; f=np.where(np.array(f)<.03,np.abs(hs),9); h=hs[f.argmin()]
                g=ap(G["ankle_rod_"+n],rodpose(n,c+rot(ax,h)@(a0-c),b,math.radians(ph)))
                v=total(g,"ankle_rod_"+n,[x for x in stat if x!="ankle_horn_"+n])
                u=max((round(vol(g,G[q].translate([0,0,-z-e])),3),q,e) for q in unit for e in (0,.5,1,1.5,2,3,4,5,6,8,10,14,20,30))
                print(n,z,"off",off,"roll",ph,"fixed parts",(round(v[0],3),v[1]),"unit passing",u,flush=True)
