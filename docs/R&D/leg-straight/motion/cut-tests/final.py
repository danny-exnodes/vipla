import json, pathlib, hashlib
G=pathlib.Path(__file__).parent; R=pathlib.Path("D:/Projects/Danny/en-gunpla/docs/R&D/leg-straight")
# geometry unchanged since the frozen copy?
diff=[p.name for p in (G/"geo/stl").iterdir() if hashlib.md5(p.read_bytes()).digest()!=hashlib.md5((R/"build/out/stl"/p.name).read_bytes()).digest()]
kd=(G/"geo/kinematics.json").read_bytes()==(R/"build/out/kinematics.json").read_bytes(); print("changed since copy:",diff,"kinematics same:",kd)
C=json.load(open(G/"cuts.json")); info=json.load(open(G/"info.json")); V=json.load(open(G/"verify.json"))
grp={n:g for g,v in info["groups"].items() for n in v}
D=["knee flex","knee extend","ankle_pitch toe_up","ankle_pitch toe_down","ankle_roll outward","ankle_roll inward","hip forward","hip rearward"]
LAY={"b_frame_and_servos":{"frame"},"c_plus_inner_black_parts":{"frame","inner"},"d_complete_with_outer_armour":{"frame","inner","outer"}}
near0={(q["a"],q["b"]):q["gap_mm"] for q in info["running_fits"]}
KEEP=lambda r:0.3 if r.get("keep") is None else r["keep"]
def brief(o):
    if o is None: return None
    x=o["changed_area_mm2"]; return dict(volume_mm3=o["volume_mm3"],share_of_part_pct=o["share_of_part_pct"],place=o["place"],largest_piece_size_mm=o["largest_piece_size_mm"],breaks_part=o["pieces_left"]>o["pieces_before"],
        visible_change_mm2_concept_views=x["concept"]["largest"],visible_change_mm2_any_of_36_views=x["ring"]["largest"])
out={}
for jd in D:
    p=json.load(open(G/f"peel_{jd.replace(' ','_')}.json")); g=1 if p["mechanism"]["angle"]>=0 else -1; j,d=jd.split()
    rows=[]
    for x in p["list"]:
        t=abs(x["angle"]); c=x["clear_angle"]
        rows.append(dict(a=x["a"],b=x["b"],groups=x["groups"],touch=t,clear=None if c is None else round(abs(c),2),keep=x["gap_to_keep_mm"],gap_at_0_mm=near0.get((x["a"],x["b"])),x=x))
    near=[dict(a=q["a"],b=q["b"],groups=[grp.get(q["a"],"frame"),grp.get(q["b"],"frame")],clear=abs(q["angle"])) for q in p["only_nearer_than_margin"]]
    m=p["mechanism"]
    mech=dict(angle=m["angle"],reason=m["reason"])
    if jd=="ankle_roll outward": mech=dict(angle=92.88,reason="dead point of an ankle crank (search extended past its usual end at 90)")
    if j=="hip": mech=dict(angle=180*g,reason="no rods; only the servo travel, sensor range +-180 of the STS3032. Collisions were searched to 130 deg")
    if jd=="knee flex": mech["note"]="Rods stop here. The gear teeth guide the knee well only to about 80 deg; play 2.6 deg at 90, 4.8 at 100, 6.5 at 105, over 8 at 110 (teeth run out)."
    if j=="knee": mech["horn_travel_used_deg"]={"flex":"117 of 180","extend":"63 of 180"}[d]
    lim=dict(a_mechanism_alone=mech)
    for n,S in LAY.items():
        q=[r for r in rows if set(r["groups"])<=S]; k=[r for r in near if set(r["groups"])<=S]
        f=min(q,key=lambda r:r["touch"],default=None); cs=[r for r in q if r["clear"] is not None]+k; h=min(cs,key=lambda r:r["clear"],default=None)
        srch=min([r for r in cs if KEEP(r)>=0.3],key=lambda r:r["clear"],default=None)
        lim[n]=dict(touch=None if f is None else dict(angle=g*f["touch"],pair=[f["a"],f["b"]]),
          clearance_0_3=None if h is None else dict(angle=g*h["clear"]+0.0,pair=[h["a"],h["b"]],gap_to_keep_mm=KEEP(h)),
          clearance_0_3_pairs_that_start_wider_than_0_3=None if srch is None else dict(angle=g*srch["clear"],pair=[srch["a"],srch["b"]]))
        if f is None: lim[n]["note"]="no contact found up to 130 deg (only partner: the assumed hip servo case)"
    # cuts
    T={(r["a"],r["b"]):r["touch"] for r in rows}; order=sorted(rows,key=lambda r:r["touch"]); cutd={(q["a"],q["b"]):q for q in C[jd]}
    peel=[]
    for i,r in enumerate(order):
        x=r["x"]; e=x.get("at_end") or {}; f5=x.get("plus_5_deg") or {}; nxt=order[i+1]["touch"] if i+1<len(order) else abs(mech["angle"])
        o=dict(order=i+1,a=r["a"],b=r["b"],groups=r["groups"],touch=g*r["touch"],clearance_0_3=None if r["clear"] is None else g*r["clear"]+0.0,gap_to_keep_mm=r["keep"],
          gap_in_straight_pose_mm=r["gap_at_0_mm"],place=(x["at_touch"] or {}).get("place"),overlap_5_deg_later_mm3=f5.get("volume_mm3"),depth_5_deg_later_mm=f5.get("depth_mm"),
          next_pair_touches_at=g*nxt,gain_if_this_and_all_before_are_solved_deg=round(nxt-r["touch"],2))
        q=cutd.get((r["a"],r["b"]))
        if q and q["at"]:
            o["material_to_remove_for_touch_free_motion_to"]={str(g*int(v)):({n:brief(z["raw"]) for n,z in s.items()} or "neither part can be cut (servo, screw, rod, pin or horn)") for v,s in q["at"].items()}
            if q.get("note"): o["note"]=q["note"]
        peel.append(o)
    start=[dict(pair=[r["a"],r["b"]],gap_at_0_mm=r["gap_at_0_mm"],touch=g*r["touch"]) for r in order if r["touch"]<5]
    out[jd]=dict(joint=j,direction=d,provisional=j=="hip",limits=lim,blocks_within_first_5_deg=start,peel=peel,pairs_that_only_come_closer_than_0_3=[dict(pair=[k["a"],k["b"]],angle=g*k["clear"]) for k in near])
    print("\n"+jd); 
    for n,q in lim.items(): print("  ",n,{k:v for k,v in q.items() if k!="note"})
    print("   start",[(s["pair"],s["touch"],s["gap_at_0_mm"]) for s in start])
# frame limit of the knee once the link pair is solved
fr=[r for r in out["knee flex"]["peel"] if r["groups"]==["frame","frame"]]; print([(r["a"],r["b"],r["touch"],r["clearance_0_3"]) for r in fr])
doc=dict(what="Largest angle of every single joint, all other joints straight. Left leg, final geometry build/out of 22 Dec 2026, computer model only.",
 signs="degrees from the straight pose; knee + flex, ankle_pitch + toe up, ankle_roll + outward (sole faces outward), hip + forward",
 method=dict(tool="motion/sim.py, corrected 22 Dec 2026 (contact counts from the first overlap); self tests 11 of 11 on this geometry",touch="overlap grew by more than 0.000001 mm3 over the straight pose, that is the first overlap. Bearings gave 0 over their range",
   clearance_0_3="first angle at which a pair has less than 0.3 mm. A pair designed closer than that (list pairs_closer_than_0_32_at_0_deg) counts from the angle where it has lost more than 0.01 mm of its designed gap; gap_to_keep_mm gives the value used. Bearings (closer than 0.06 mm: pins, horns, cups) are tested for contact only.",
   groups="frame = bones, servos, pins, screws, rods; inner = black, bead, gunmetal, light covers; outer = white, gold, carbon shells",
   independent_check="46 pairs in the 6 knee and ankle directions compared with a separate program (own kinematics, surface points): this tool reports contact 0.00 to 0.31 deg earlier, never later; no pair is missing on either side",
   rod_spin="free spin of the ankle rods set to either end instead of the middle: frame limits change by 0.03 deg at most",
   cuts="volume one part must lose so that the other passes, swept in 1 deg steps, no clearance added. Pairs whose contact angle did not cross a target in the correction of 22 Dec keep the earlier volumes, which can lack up to 0.02 mm3. Visible change = area whose surface moves by more than 0.1 mm in the straight pose: 6 concept views and 36 views all round, left leg alone. Strength and wall thickness after the cut were not tested."),
 pairs_closer_than_0_32_at_0_deg=[dict(pair=[q["a"],q["b"]],gap_mm=q["gap_mm"]) for q in info["running_fits"]],
 directions=out,
 combined_cut_tests=dict(note="cuts of one direction applied together in a temporary copy, simulator run again with all 112 parts. 'touch' = cut without clearance; the cut pairs themselves count from 0.02 mm3 in both, because the stepwise cut leaves tiny ridges; '0.3 mm' = cut widened by 0.3 mm. build/out was not changed.",
   results={n:{m:dict(direction=o["direction"],total_mm3=o["total_mm3"],new_touch=o["new_touch"],new_clearance_0_3=o["new_clear"],cuts={k:brief(c) for k,c in o["cuts"].items()}) for m,o in q.items()} for n,q in V.items()}),
 hip=dict(status="PROVISIONAL. No pelvis, hip roll or hip yaw is designed. The only partner is a plain box for the assumed hip servo STS3032.",
   notch="The notch in thigh_inner_black was cut for the straight pose: 0.27 mm gap at 0 deg. It alone stops the hip at %.1f forward and %.1f rearward; thigh bone and all other thigh parts pass the box up to 130 forward. Rearward the hip strut follows at %.1f."%(out["hip forward"]["peel"][0]["touch"],-out["hip rearward"]["peel"][0]["touch"],-out["hip rearward"]["peel"][1]["touch"]),
   builder_pelvis="Not usable. pelvis_ny/py of vipla/armors/Tusker/vpii/assembly, raised by 25.3 mm from hip height 220.5 to 245.8, already overlap the straight thigh by 823 mm3 (1827 + 817 mm3 without the move). The hip point also differs by 33 mm sideways, and pelvis_ny is not watertight. Any angle from it would be 0.",
   other_leg="left leg against a mirrored straight right leg, 2 deg steps: no contact from -130 to 130"))
(R/"motion/single-joints.json").write_text(json.dumps(doc,ensure_ascii=False,indent=1),encoding="utf-8")
json.dump({k:v["limits"] for k,v in out.items()},open(G/"limits.json","w")); print((R/"motion/single-joints.json").stat().st_size)
