"""straight removal of every armour part, in order; frame, legs (straight) and the parts still mounted as obstacles. mm3 of overlap along the way"""
import sys,pickle;sys.path.insert(0,"D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build")
import kit,numpy as np,manifold3d as mf,frame_pelvis as fp
O="D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/out-armour/"; F=pickle.load(open("frame.pkl","rb"))
def man(v,f):
    q=mf.Manifold(mf.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32))); return q if q.volume()>0 else mf.Manifold(mf.Mesh(np.asarray(v,np.float32),np.asarray(f,np.uint32)[:,::-1].copy()))
A={n:man(m.v,m.t) for n,m in kit.load(O+"print").items()}; mir=lambda q:q.mirror((1,0,0)); cen=("crotch_plate","front_cover","rear_plate","stand_plug")
S=kit.load("D:/Projects/Danny/en-gunpla/docs/R&D/hip-pelvis/build/out/stl")
fr={n:man(v,f) for n,(b,v,f) in F.items() if b not in("yoke_way","pel_way") and n not in("stand_tube",)}
thigh={n:man(S[n].v,S[n].t) for n in["thigh_shell_outer","thigh_shell_inner","thigh_carbon_front","thigh_carbon_rear","thigh_gap","thigh_slot","hip_strut","knee_servo"]}
thn=[n for n,(b,v,f) in F.items() if b=="thigh"]
up=fp.L[:3,2]; fr_dir=fp.L[:3,1]
lift=lambda k:[tuple(up*1.4),tuple(-fr_dir)]
order=[("stand_plug",[(0,-1,0)]),("belt_gold",[(-1,0,0)]),("belt_white",[(-.93,-.1,.35)]),("crotch_plate",[(0,1,0)]),("crotch_strut",[(0,1,0)]),("front_cover",[(0,1,0)]),("rear_plate",[(0,-1,0)]),("buttock_shell",[(-.08,-1,0)]),("buttock_rim",["lift"]),("belt_liner",[(-1,0,0),(-1,0,.3)]),("hip_drum",[tuple(fr_dir)])]
left=dict(A)
for n,ds in order:
    q=left.pop(n); yk=n in("buttock_shell","buttock_rim","hip_drum")
    for legon in ((True,False) if yk or n in("belt_liner",) else (True,)):
        obs={**left,**{k:v for k,v in fr.items() if legon or k not in thn}}; obs.update({k+"_R":mir(v) for k,v in left.items() if k not in cen})
        if legon: obs.update(thigh)
        for d in ds:
            pre=np.zeros(3)
            if isinstance(d,str): pre=up*2.6; d=-fr_dir
            d=np.array(d,float);d/=np.linalg.norm(d); worst={}
            for t in [.2,.4,.7,1,1.5,2,2.5,3,3.5,4,5,6,7,8,10,12,14,17,20,24,28,33]:
                m=q.translate(tuple(pre+d*t)); bb=m.bounding_box()
                for k,o in obs.items():
                    b=o.bounding_box()
                    if any(bb[i]>b[i+3] or b[i]>bb[i+3] for i in range(3)): continue
                    v=(m^o).volume()
                    if v>.03 and v>worst.get(k,(0,0))[0]: worst[k]=(round(v,2),t)
            print(n,"leg on" if legon else "leg off",np.round(d,2).tolist(),dict(sorted(worst.items(),key=lambda x:-x[1][0])[:6]))
