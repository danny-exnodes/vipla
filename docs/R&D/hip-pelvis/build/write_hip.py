"""Saves out-frame: STL, manifest.json, kinematics.json, and ../interface.json. "$VIPLA_PY" write_hip.py"""
from frame_pelvis import *
import hip_load
P = build(); OUT.mkdir(exist_ok=True); r4 = lambda v: np.round(np.asarray(v, float), 4).tolist()
MID = {"pelvis_frame", "waist_servo", "waist_horn", "waist_key", "stand_tube"}
man_ = []
for n, (b, m, w) in P.items():
    t = tm(m); t.export(OUT / f"{n}.stl"); c = trimesh.load(OUT / f"{n}.stl")
    man_.append(dict(file=f"{n}.stl", name=n, body=b, side="middle" if n in MID else "left, mirror x -> -x for the right", what=w, module="leg" if b == "thigh" else "hip", colour="black" if n in ("hip_well", "thigh_inner_black") else "gunmetal",
                     volume_mm3=round(m.volume(), 1), bodies=len(m.decompose()), watertight=bool(c.is_watertight), box=r4(m.bounding_box()), replaces=n if (STL / f"{n}.stl").exists() else ""))
json.dump(dict(frame="world mm, left leg, mean stance", parts=man_, thigh_parts_changed=["thigh_bone", "thigh_inner_black", "hip_well", "hip_disc"], thigh_parts_new=["hip_lock"], thigh_parts_removed=["screw_hip_1", "screw_hip_2", "screw_hip_3", "screw_hip_4"], thigh_parts_same_but_hip_side=["hip_strut"], trims_mm3=json.load(open(STL.parent / "snap-hip.json"))), open(OUT / "manifest.json", "w"), indent=1)
KN = json.loads(json.dumps(K)); J = KN["joints"]; hr = J["hip_pitch"]
hr.update(parent="yoke", child="thigh", status="4 mm shaft in two 684ZZ, driven by a link", range_forward=RANGE["pitch"], note="forward = NEGATIVE turn"); hr.pop("servo_case_direction", None)
KN["joints"] = dict(hip_roll=dict(parent="pelvis", child="yoke", point=PR.tolist(), axis=[0, 1, 0], range=RANGE["roll"], positive_turn_moves="foot outward -x"), **J,
    roll_servo_shaft=dict(parent="pelvis", child="roll_horn", point=[-17., -15.5, 274.5], axis=[0, 1, 0]), pitch_servo_shaft=dict(parent="yoke", child="pitch_horn", point=r4(W(-12.7, *SP)), axis=r4(U)), waist_yaw=dict(parent="pelvis", child="abdomen", point=[0, 7.58, 289.5], axis=[0, 0, 1]))
a, b = p_pins(0); c, d = r_pins(0)
KN["rods"].update(pitch_link=dict(body="pitch_link", drives="hip_pitch", on_horn=r4(W(-11.2, *a)), on_flange=r4(W(-11.2, *b)), length=round(math.dist(a, b), 3), crank_radius=6., lever=8.5), roll_link=dict(body="roll_link", drives="hip_roll", on_horn=r4([c[0], -17, c[1]]), on_yoke=r4([d[0], -17, d[1]]), length=round(math.dist(c, d), 3), crank_radius=6., lever=9.))
for n, (b_, m, w) in P.items():
    if b_ == "thigh": continue
    KN["bodies"].setdefault(b_, dict(what="hip module", parts=[]))["parts"].append(n)
KN["bodies"]["flange"]["what"] = "hip module, output of the pitch joint; turns with the thigh"
t = KN["bodies"]["thigh"]["parts"]; KN["bodies"]["thigh"]["parts"] = [n for n in t if n != "hip_lock"] + ["hip_lock"]
KN["servo_table"] = dict(pitch_forward_to_servo=[[p, round(solve(SP, 6, 270., 8.5, 270., p) - 270, 2)] for p in range(-10, 46, 5)], roll_outward_to_servo=[[r, round(-(solve(SR, 6, -50., 9., -30., -r) + 50), 2)] for r in range(-5, 21, 5)])
json.dump(KN, open(OUT / "kinematics.json", "w"), indent=1)
leg, fl, yo, R = hip_load.table(); g = leg[0]; F = g * 9.81e-3
I = dict(units="mm, deg, N, kg cm", frame="world, left leg, straight pose; right = mirror x -> -x", between=["hip module (flange)", "leg module (thigh_bone)"],
    flange=dict(origin=P0.tolist(), axis_outward=r4(U), front=r4(L[:3, 1]), up=r4(L[:3, 2]), local="X outward from the outer face of hip_disc, F front, U up", contact_plane_X=[-7.1, -7.0], leg_plate_X=[-7.0, -4.6], hub="round 7.2, X -7.1..-2.9, with two lugs out to radius 5"),
    pins=[dict(d=3.0, FU=list(PIN1), out_of_flange=2.0, hole=3.04, centre=r4(W(-6, *PIN1))), dict(d=2.0, FU=list(PIN2), out_of_flange=2.0, hole=2.04, centre=r4(W(-6, *PIN2)))],
    lock=dict(kind="bayonet ring hip_lock, quarter turn, resin, no thread", reach="pull hip_disc off, turn with a flat tool in the two notches", secured_by="click bump, and two keys behind hip_disc: the disc seats only on a closed lock"),
    move="on: leg up, 4.9 mm outside its seat, then 4.9 mm inward along the axis; off: 4.9 mm outward, 18 mm straight down, 1.5 mm further out during the next 6 mm down, then straight down (further out too early hits yoke and pitch servo)",
    axes=dict(roll=dict(point=PR.tolist(), axis=[0, 1, 0], range=RANGE["roll"]), pitch=dict(point=P0.tolist(), axis=r4(U), range=RANGE["pitch"], forward="negative right-hand turn")),
    largest_load=dict(leg_g=round(g, 1), weight_N=round(F, 2), pitch_static_kgcm=round(float(np.abs(R[:, 2]).max()), 2), roll_static_kgcm=round(float(np.abs(R[:, 3]).max()), 2), pitch_at_servo_stall_kgcm=round(4.5 * float(R[:, 4].max()), 1), pin_force_static_N=round(float(np.abs(R[:, 2]).max()) * 98.1 / math.dist(PIN1, PIN2), 1), pin_force_stall_N=round(4.5 * float(R[:, 4].max()) * 98.1 / math.dist(PIN1, PIN2), 1)),
    cables=dict(wires=3, use="one serial-bus cable (STS and SCS servos share it): supply, ground, data", plug="3-pin in-line plug, 1.25 mm pitch, type not chosen", place="NOT MODELLED: loose in front of the flange beam, needs about 40 mm slack so that it is opened when the leg is lowered"),
    volumes=dict(frame="yoke frame at roll 0", hip_side="out-frame/volume_hip_side.stl", leg_side="out-frame/volume_leg_side.stl", rule="each side stays inside its own volume; gap between them 0.3 mm by design. The flange itself is the interface and lies in neither", leg_against_pelvis="out-frame/keepout_moving_left.stl"))
json.dump(I, open(ROOT / "interface.json", "w"), indent=1)
print("not watertight:", [q["name"] for q in man_ if not q["watertight"]], "| several bodies:", [q["name"] for q in man_ if q["bodies"] != 1]); print(json.dumps(I["largest_load"])); print({n: round(P[n][1].volume() * 1.15e-3, 1) for n in ("pelvis_frame", "hip_yoke", "hip_flange")}, "g")
# are the plain pins caught by a neighbour in every pose?
free = []
for p in range(-10, 46, 5):
    o = p_crankpin(p); fl = T(P["hip_flange"][1], Mp(p))
    if (o.translate(tuple(U * .8)) ^ fl).volume() < .3: free.append(("pitch crank pin outward", p))
for r in range(-5, 21, 5):
    if (r_crankpin(r).translate((0, -1.2, 0)) ^ P["pelvis_frame"][1]).volume() < .3: free.append(("roll crank pin rearward", r))
    v = (ycyl(*r_pins(r)[1], 1., -18.4, -12.8).translate((0, -1., 0)) ^ P["pelvis_frame"][1]).volume()
    if v < .3: free.append(("roll arm pin rearward", r, round(v, 2)))
print("pins without a stop:", free or "none")
