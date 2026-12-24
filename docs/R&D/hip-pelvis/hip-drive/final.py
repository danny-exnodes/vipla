import sys;sys.path.insert(0,sys.argv[1]);from opt2 import *
F={**BASE,"Rp":8.5,"ap":270.,"bp":270.,"Rr":9.,"ar":-50.,"br":-30.}
def mk():
    h=Hip(**F); h.thnew["arm_lug"]=bar(h.loc(-9.7,0,0),h.loc(-9.7,0,-8.5),U,6,0,3)
    y1,y0=6.8,-18.8
    h.yoke["yoke_web"]=h.yoke["yoke_web"]-box((-60,6.4,250.5),(0,30,290))
    h.pel["plate_front"]=box((-30,y1,256.5),(0,y1+3,268)); h.pel["plate_rear"]=box((-30,y0-3,256.5),(0,y0,268))
    h.pel["spine"]=box((-6,y0,257.2),(6,y1-6,268)) ; h.pel["spine"]=h.pel["spine"]-box((-7,-1.5,250),(7,30,300))
    return h
if __name__=="__main__":
    a=stl(V+"links/abdomen.stl");pl=stl(V+"links/pelvis.stl")
    for n,m in(("abd",a),("pelvis",pl)):
        s=m.section([1,0,0],[0.01,0,0]); print(n,[ (q[:,1].min().round(1),q[:,1].max().round(1),q[:,2].min().round(1),q[:,2].max().round(1)) for q in s.discrete])
    h=mk();am=man(a);print("abdomen link x waist servo horn",(am^h.pel["waist_servo"]).volume().__round__(1)," other pel:",{n:round((am^m).volume(),1) for n,m in h.pel.items() if (am^m).volume()>.1})
    ns=list(h.pel);print("pel internal gaps",{(a,b):round(h.pel[a].min_gap(h.pel[b],2),2) for i,a in enumerate(ns) for b in ns[i+1:] if h.pel[a].min_gap(h.pel[b],2)<.8})
    print("roll servos left/right gap",round(h.rs.min_gap(T(h.rs,MIR),20),2))
    import run3
    run3.Hip=lambda **k:mk(); full("FINAL",**F)
    for r in(-5,0,10,15,18,20): print("roll",r,[tuple(np.round(loads(h,q,r),2)) for q in(-10,0,15,30,45)])
