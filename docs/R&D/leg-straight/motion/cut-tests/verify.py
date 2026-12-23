from cuts import *
import cuts
# (direction, sweep to, {pair: part to cut})
CASES={
 "knee flex 22":("knee flex",21.6,{("knee_skirt","shin_shell"):"knee_skirt",("knee_drum_out","shin_bone"):"knee_drum_out",("knee_drum_out","thigh_bone"):"knee_drum_out",("knee_link","thigh_bone"):"thigh_bone",("knee_drum_out","knee_post_frame"):"knee_post_frame"}),
 "knee flex 30":("knee flex",30.4,{("knee_skirt","shin_shell"):"knee_skirt",("knee_drum_out","shin_bone"):"knee_drum_out",("knee_drum_out","thigh_bone"):"knee_drum_out",("knee_link","thigh_bone"):"thigh_bone",("knee_drum_out","knee_post_frame"):"knee_post_frame",("knee_barrel","knee_post_frame"):"knee_post_frame"}),
 "toe down 17":("ankle_pitch toe_down",17.8,{("ankle_column","ankle_core"):"ankle_core",("ankle_column","shin_bone"):"shin_bone",("ankle_column","ankle_rod_upper"):"ankle_column",("ankle_column","ankle_rod_lower"):"ankle_column",("ankle_core","instep_plate"):"instep_plate",("ankle_rear_plate","shin_bone"):"shin_bone",("ankle_rod_upper","servo_clamp_mid"):"servo_clamp_mid",("ankle_core","ankle_disc_out"):"ankle_core"}),
 "toe up 4":("ankle_pitch toe_up",4.3,{("ankle_column","ankle_core"):"ankle_column",("ankle_column","shin_bone"):"ankle_column",("ankle_core","foot_core"):"ankle_core",("ankle_core","instep_plate"):"instep_plate",("ankle_rod_upper","shin_bone"):"shin_bone",("ankle_core","ankle_rod_upper"):"ankle_core"}),
 "roll out 12":("ankle_roll outward",12.4,{("ankle_column","foot_core"):"foot_core",("ankle_disc_out","foot_core"):"ankle_disc_out",("ankle_core","foot_core"):"foot_core",("ankle_core","instep_plate"):"ankle_core",("ankle_column","foot_riser"):"ankle_column",("ankle_core","ankle_rod_lower"):"ankle_core"}),
 "roll in 6":("ankle_roll inward",6.1,{("ankle_rod_upper","foot_riser"):"foot_riser",("ankle_column","foot_core"):"foot_core"}),
}
def run(job_):
    name,mode=job_
    if cuts._L is None: init()
    L=sim.Leg(G/"geo"); jd,th,P=CASES[name]; j,d=jd.split(); g=1 if d==sim.JOINTS[j][0] else -1; cut={}
    for (a,b),n in P.items():
        A,B=L.g(a)[0],L.g(b)[0]; I0=[]
        for v in np.r_[np.arange(0.5,th,0.5),th]:
            T=L.mech.pose(**{j:g*v})[0]; R=np.linalg.inv(T[L.body[a]])@T[L.body[b]]
            for s in (SHIFT if mode=="0.3 mm" else SHIFT[:1]):
                I=A^B.transform(R[:3]).translate(s.tolist())
                if I.is_empty(): continue
                I0.append(I if n==a else I.translate((-s).tolist()).transform(np.linalg.inv(R)[:3]))
        if I0: cut.setdefault(n,[]).append(mf.Manifold.batch_boolean(I0,mf.OpType.Add))
    out={}
    for n,c in cut.items():
        c=mf.Manifold.batch_boolean(c,mf.OpType.Add); out[n]=side(n,c); K=L.g(n)[0]-c
        b=np.array(K.bounding_box()); L._g[n]=(K,b[:3],b[3:])
    # the cut is a union of 0.5 deg steps: tiny ridges stay, so the cut pairs themselves count from 0.02 mm3; all other pairs from the first overlap
    r=L.free_range(j,d,jobs=1,remove=list(P))
    if True:
        L.touch=0.02; Q=[L.free_range(j,d,[a,b],jobs=1) for a,b in P]
        for k in ("touch","clear"): r[k]=min((x for x in (r[k],*(q[k] for q in Q)) if x),key=lambda x:abs(x["angle"]),default=None)
    f=lambda x:None if x is None else {k:x[k] for k in ("angle","a","b")}
    return name,mode,dict(direction=jd,swept_to=th,cuts=out,total_mm3=round(sum(o["volume_mm3"] for o in out.values()),1),new_touch=f(r["touch"]),new_clear=f(r["clear"]))
if __name__=="__main__":
    t=time.time(); R={}
    with ProcessPoolExecutor(6) as e:
        for n,m,o in e.map(run,[(n,m) for n in CASES for m in ("touch","0.3 mm")]):
            R.setdefault(n,{})[m]=o; print(n,m,o["total_mm3"],o["new_touch"],o["new_clear"],{k:(v["volume_mm3"],v["changed_area_mm2"]["concept"]["largest"],v["changed_area_mm2"]["ring"]["largest"],v["pieces_left"],v["pieces_before"]) for k,v in o["cuts"].items()},round(time.time()-t),flush=True); json.dump(R,open(G/"verify.json","w"),indent=1)
