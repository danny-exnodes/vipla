"""Writes contract.json and the three territory solids.   "$VIPLA_PY" "docs/R&D/upper-body/contract/make.py"      then run gate.py
All numbers that may be changed stand in the block NUMBERS. Left side (x < 0); the right side is the mirror image x -> -x."""
import datetime

from lib import *

# ------------------------------------------------------------------ NUMBERS
WAIST, CRUNCH = (0, 7.58, 289.5), (0, 7.58, 323.5)           # waist fixed by the pelvis
NECK_Y, YAW_TIP, PITCH_Z = 0.0, 404.5, 436.0
SHOULDER, TIP_X = (-43.7, -8.3, 374.4), -41.7                 # pitch axis; spline tip of the pitch servo
ROLL, ROLL_TIP_Y, ROLL_LEAN = (-66.0, 0.0, 369.5), 2.1, 30.9   # lean: long side of the case from straight up towards the body
ELBOW, ELBOW_AX = (-82.5, -23.4, 306.3), (0.9485, 0.1044, -0.2991)   # axis of the round disc in the pictures (old model: 21 mm higher); points to the body
ELBOW_OUT, ELBOW_TURN = 17.6, -3.7                            # shaft points outward: spline tip this far outside ELBOW; turn of the case about ELBOW_AX
WRIST, WRIST_TIP = (-104.6, 8.0, 233.0), 37.0                 # any point of the wrist line will do; spline tip this far above it
WRIST_AX, WRIST_LONG = (-0.3103, 0.4355, -0.8451), (-0.8588, 0.2529, 0.4456)   # 5.9 deg off the line elbow-wrist
TWIST = (-69.3, -17.1, 345.0)
R_DRUM, X_IN, X_OUT, GAP = 34.0, -44.0, -49.0, 0.3             # border chest/arm: x = X_IN inside the radius R_DRUM about the pitch axis, X_OUT outside it
Z_ROLL = 352.0                                               # below: turns with shoulder_roll; above: pad and yoke
R_NECK, R_COLLAR, Z_COLLAR = 13.0, 18.3, 419.5               # neck column that turns; inner radius and top of the collar
LIMITS = {"waist_yaw": (-30, 30), "crunch": (-25, 15), "neck_yaw": (-60, 60), "neck_pitch": (-20, 20), "shoulder_pitch": (-20, 90), "shoulder_roll": (0, 90),
          "arm_twist": (-45, 45), "elbow": (-90, 70), "wrist": (-90, 90)}
SWEEP = 0.5                                                  # grow() is a 14-point star: 0.5 leaves at least 0.3 in every direction
NOD = {"joint": "neck_pitch", "against": "neck_yaw", "at": [-60, -45, -30, 30, 45, 60], "least": [-10, -15, -20, -20, -15, -10]}      # full nod only while the face looks forward
SPREAD = {"joint": "shoulder_roll", "against": "hip_roll", "at": [-5, 10, 11, 20], "least": [0, 0, 5, 5]}      # legs spread: the hand meets the thigh, 5 deg outward clears it
SKIN = 2.62 * 1.1                                            # mm of resin per mm2 of outer surface: printed parts of the finished leg 132.7 cm3 on 507 cm2; 10 % more for pins and cables


FACES = {"shoulder": "arm face touches the flange at x -44.30 inside r 12.0; outside r 12.0 it starts at x -44.40, because the front ring of the chest (r 13.37) ends at x -44.05",
         "neck": "neck face touches the flange at z 404.50 inside r 11.5; outside r 11.5 it starts at z 404.80; the front ring (r 12.87) ends at z 404.25",
         "waist": "abdomen face touches the flange at z 290.90 inside r 12.0; outside r 12.0 it starts at z 290.95; pocket r 13.7 below that for t_waist_ring (r 13.37, up to z 290.65)"}
RING = {"part": "t_waist_ring", "body": "pelvis", "why": "the horn in the pelvis has no lip; without this ring it is held by friction on the spline only",
        "ring": "as the front ring of common/joints.cradle: r 13.37, z 283.95 to 290.65, lip over the flange (d 24.04); goes on after horn and flange, straight down",
        "catch": "two legs, x 7.4 to 8.4 (both sides), y 4 to 14, from z 284 down; hooks outward to x 9.2, z 276.9 to 277.85, under the ledge of pelvis_frame at z 278.0 (ledge x 8.7 to 9.9, y -1 to 18.5)",
        "bend_mm": 0.5, "free_length_mm": 6.0, "strain_percent": 2.1, "checked": "simple solid: seated free, way down free with bent legs, 0.5 mm up without bending hits the ledge; strain by formula",
        "horn": "waist_horn of lower-body is the horn: the torso does not add a second one (merge.py turns it with the abdomen). The four 1.6 mm wires cross it by 16.1 mm3: list them in press_fits"}
BLADE = "the tip of the blade touches the back plate of the chest; the software keeps out of this box of angles (a slightly over-stretched elbow with the arm raised)"


# ------------------------------------------------------------------ outer solid, territories
def source():
    f = UP / "ref/outer.stl"
    return (f, load(f, 0.02)) if f.exists() else (ROOT / "docs/vipla/frames/VPII/concept.stl", load(ROOT / "docs/vipla/frames/VPII/concept.stl", 0.02))


def around(p, r, x0, x1):
    """Cylinder along x about the point p."""
    return cyl(r, x0, x1, n=180).translate((0, p[1], p[2]))


def post(r, z0, z1, r1=None):
    """Cylinder or cone about the neck axis."""
    return mf.Manifold.cylinder(z1 - z0, r, r1 or r, 180).translate((0, NECK_Y, z0))


def grow(m, d):
    s = d / math.sqrt(3)
    v = [(d, 0, 0), (0, d, 0), (0, 0, d)] + [(s * a, s * b, s) for a in (1, -1) for b in (1, -1)]
    return add([m] + [m.translate(tuple(k * c for c in q)) for q in v for k in (1, -1)])


def big(m):
    p = m.decompose()
    return max(p, key=lambda q: q.volume())


def arm_space(shift):
    """Left arm side of the border, moved outward by shift."""
    p = SHOULDER
    return add([around(p, R_DRUM - shift, -200, X_IN - shift), box((-200, -200, 100), (X_OUT - shift, 200, 500))])


def split(outer):
    """-> solids of the bodies: torso, arm, neck, head"""
    zw, zf = WAIST[2] + GAP, YAW_TIP + GAP
    below = box((-200, -200, 100), (-66, 200, zw + 1))                                  # forearm and hand hang beside the hip, which ends at x -63.9
    arm = big(outer ^ add([arm_space(GAP) ^ box((-200, -200, zw), (0, 200, 500)), below]))
    wall, ax = box((X_OUT - SWEEP, -200, 200), (100, 200, 500)), np.subtract(TWIST, ELBOW)        # the arm below the pad keeps clear of the chest while it twists
    turned = add([put(wall, rot(TWIST, ax, -a)) for a in range(LIMITS["arm_twist"][0], LIMITS["arm_twist"][1] + 1, 1)]) ^ box((-200, -200, 0), (0, 200, Z_ROLL + 0.3))
    arm0, arm = arm, big(arm - turned)
    up = big(outer.trim_by_plane((0, 0, 1), zw) - arm_space(0) - mirror(arm_space(0)))
    neck = up ^ post(R_NECK, zf, 424)
    head0 = up ^ add([box((-60, -80, Z_COLLAR), (60, 80, 500)), box((-60, -4, 410), (60, 80, 500)), box((-24, 17, 399.5), (24, 80, 500))])
    nod = range(LIMITS["neck_pitch"][0], LIMITS["neck_pitch"][1] + 1, 5)
    tilt = [rot((0, NECK_Y, PITCH_Z), (1, 0, 0), p) for p in nod]
    hollow = grow(add([put(post(R_NECK + 0.4, 380, 424), np.linalg.inv(T)) for T in tilt]), GAP)            # the neck as the head sees it
    head = big(head0 - hollow)
    low = head.trim_by_plane((0, 0, -1), -432).simplify(0.05)
    turn = []
    for lo in sorted(set(NOD["least"])):                     # helmet over all nods allowed there, then turned
        nods = add([put(low, rot((0, NECK_Y, PITCH_Z), (1, 0, 0), p)) for p in np.arange(lo, LIMITS["neck_pitch"][1] + 1, 2)]).simplify(0.03)
        turn += [put(nods, rot((0, NECK_Y, 0), (0, 0, 1), y)) for y in np.arange(LIMITS["neck_yaw"][0], LIMITS["neck_yaw"][1] + 0.1, 1.5) if least(NOD, y) == lo]
    sweep = grow(add(turn).simplify(0.03), SWEEP + 0.55)
    m = {p["name"]: p for p in read(RD / "lower-body/out/manifest.json")["parts"]}
    belt = [load(RD / "lower-body/out/stl" / m[n]["file"], 0.03) for n in read(RD / "lower-body/out/kinematics.json")["bodies"]["pelvis"]["parts"] if n in m and n not in ("waist_horn", "waist_servo", "stand_tube", "stand_plug")]
    belt = add([(b + mirror(b)).trim_by_plane((0, 0, 1), WAIST[2] - 1) for b in belt])
    belt = grow(add([put(belt, rot(WAIST, (0, 0, 1), y)) for y in range(-31, 32)]).simplify(0.03), SWEEP + 0.25) if not belt.is_empty() else belt
    up0, up = up, big(up - belt)
    rest = big(up - head0 - post(R_COLLAR, YAW_TIP, 500))
    torso = big(rest - sweep)
    hit = rest ^ sweep
    cm = lambda m: round(m.volume() / 1000, 2)
    return torso, arm, neck, head, {"torso_cut_by_head_sweep_cm3": cm(hit), "torso_cut_where": bounds(hit).round(1).tolist() if hit.volume() > 1 else None, "head_cut_by_nodding_neck_cm3": cm(head0 ^ hollow),
                                    "arm_cut_for_twist_cm3": cm(arm0 ^ turned), "belly_cut_by_belt_cm3": cm(up0 ^ belt), "chest_cut_beyond_shoulder_border_cm3": cm(up_flank(outer, arm)), "cm3": {"torso": cm(torso), "arm": cm(arm), "neck": cm(neck), "head": cm(head)}}


def up_flank(outer, arm):
    """What lies outside the chest border but is not arm: the lost flank."""
    m = (outer ^ box((-66, -200, WAIST[2] + 1), (0, 200, 420)) ^ arm_space(0)) - arm
    return m


# ------------------------------------------------------------------ servos, joints, flanges
def servos():
    w, ax, s, c = unit(WRIST_AX), -unit(ELBOW_AX), (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))
    return w, {
        "waist_servo": ("STS3032", "pelvis", "waist_yaw", pose((0, 7.58, 288.3), (0, 0, 1), (0, 1, 0)), True, "in the pelvis, done, for reference only", None),
        "crunch_servo": ("STS3032", "abdomen", "crunch", pose((14.5, *CRUNCH[1:]), (1, 0, 0), (0, 0, -1)), True, "long side down", "moving shell"),
        "shoulder_pitch_servo": ("STS3032", "chest", "shoulder_pitch", pose((TIP_X, *SHOULDER[1:]), (-1, 0, 0), (0, -1, 0)), True, "long side back", "moving shell"),
        "neck_yaw_servo": ("SCS0009", "chest", "neck_yaw", pose((0, NECK_Y, YAW_TIP), (0, 0, 1), (0, -1, 0)), True, "long side back", "fixed single shell"),
        "neck_pitch_servo": ("SCS0009", "head", "neck_pitch", pose((-12.7, NECK_Y, PITCH_Z), (-1, 0, 0), (0, s(64), c(64))), True, "crosswise, long side to the front and up", "shell with an overlay"),
        "shoulder_roll_servo": ("STS3032", "shoulder", "shoulder_roll", pose((ROLL[0], ROLL_TIP_Y, ROLL[2]), (0, 1, 0), (s(ROLL_LEAN), 0, c(ROLL_LEAN))), True, "shaft forward, long side up and leaning to the body", "shell with an overlay"),
        "elbow_servo": ("SCS0009", "arm_lower", "elbow", pose(np.add(ELBOW, ax * ELBOW_OUT), ax, rot((0, 0, 0), ELBOW_AX, ELBOW_TURN)[:3, :3] @ [0, 0, 1.0]), True, "direct drive, shaft outward, long side up", "fixed single shell"),
        "wrist_servo": ("SCS0009", "forearm", "wrist", pose(np.subtract(WRIST, w * WRIST_TIP), w, WRIST_LONG), False, "straight shaft to the hand", "fixed single shell"),
    }


def hold(joints, one):
    """Crunch angles that may be held with the rated torque: {arm forward: [from, to]}, elbows 0 to 70, every outward angle and nod."""
    t = {}
    for p in (-20, -10, 0, 10, 20, 30, 45, 60, 75, 90):
        ok = [c for c in range(LIMITS["crunch"][0], LIMITS["crunch"][1] + 1) if all(abs(gravity(joints, one, "crunch", dict(crunch=c, shoulder_pitch=p, shoulder_roll=r, elbow=e, neck_pitch=n))) <= 1.5 for r in (0, 45, 90) for e in (0, 35, 70) for n in (-20, 0, 20))]
        t[p] = [min(ok), max(ok)]
    return t


def main():
    if "--unlock" not in sys.argv and (HERE / "contract.json").exists() and read(HERE / "contract.json").get("locked"):
        sys.exit("contract.json is locked; only the contract agent changes it: make.py --unlock, then gate.py --lock")
    src, outer = source()
    torso, arm, neck, skull, info = split(outer)
    head = neck + skull                                      # one file, two bodies
    for n, m in (("torso", torso), ("arm", arm), ("head", head)):
        save(m, HERE / f"territory-{n}.stl")
        print(n, round(m.volume() / 1000, 1), "cm3", bounds(m).round(1).tolist())
    print(info)
    w, sv = servos()
    size = read(UP / "common/sizes.json")["sets"]
    r = lambda a, n=4: np.round(np.asarray(a, float), n).tolist()
    J = lambda parent, child, point, axis, servo, plus, name: dict(parent=parent, child=child, point=r(point), axis=r(unit(axis), 5), range=list(LIMITS[name]), servo=servo, plus_moves=plus)
    joints = {
        "waist_yaw": J("pelvis", "abdomen", WAIST, (0, 0, 1), "waist_servo", "left shoulder to the rear", "waist_yaw"),
        "crunch": J("abdomen", "chest", CRUNCH, (1, 0, 0), "crunch_servo", "chest backward; minus = bend forward", "crunch"),
        "neck_yaw": J("chest", "neck", (0, NECK_Y, YAW_TIP), (0, 0, 1), "neck_yaw_servo", "face to the left", "neck_yaw"),
        "neck_pitch": J("neck", "head", (0, NECK_Y, PITCH_Z), (1, 0, 0), "neck_pitch_servo", "face up; minus = nod", "neck_pitch"),
        "shoulder_pitch": J("chest", "shoulder", SHOULDER, (1, 0, 0), "shoulder_pitch_servo", "arm forward", "shoulder_pitch"),
        "shoulder_roll": J("shoulder", "upper_arm", ROLL, (0, 1, 0), "shoulder_roll_servo", "arm outward", "shoulder_roll"),
        "arm_twist": J("upper_arm", "arm_lower", TWIST, np.subtract(TWIST, ELBOW), None, "elbow front outward; passive ring with clicks", "arm_twist"),
        "elbow": J("arm_lower", "forearm", ELBOW, ELBOW_AX, "elbow_servo", "hand forward and up", "elbow"),
        "wrist": J("forearm", "hand", WRIST, w, "wrist_servo", "turn about the shaft that points to the hand", "wrist"),
    }
    joints["arm_twist"]["passive"] = True

    def flange(kind, joint, M, body_side, module, plug):
        q = size[kind]["size"]
        pins = [dict(d=p["d"], hole={3.0: 3.04, 2.0: 2.04}[p["d"]], local_yz=p["yz"], centre_at_contact=r(np.asarray(M) @ [q["contact_x"], *p["yz"], 1])[:3], in_flange_mm=p["in_flange_mm"], in_module_mm=p["in_module_mm"]) for p in q["pins"]]
        return dict(set=kind, joint=joint, matrix=r(M, 6), axis_outward=r(np.asarray(M)[:3, 0], 5), contact=r(np.asarray(M) @ [q["contact_x"], 0, 0, 1])[:3], end=r(np.asarray(M) @ [q["end_x"], 0, 0, 1])[:3],
                    body_side=dict(owner=body_side, d=q["outer_diameter_body_side"], x=[q["back_x"], q["contact_x"]]), module_side=dict(owner=module, d=q["outer_diameter_in_module"], x=[q["contact_x"], q["end_x"]]),
                    pins=pins, lock="quarter-turn ring with click, cover disc seats only on a closed lock", plug_travel_mm=q["plug_travel"], plug_in=plug)
    flanges = {
        "waist": flange("flange_sts_horn", "waist_yaw", sv["waist_servo"][3], "torso (sits on the waist horn of the pelvis and must hold it)", "torso", "torso straight down"),
        "shoulder": flange("flange_sts_horn", "shoulder_pitch", sv["shoulder_pitch_servo"][3], "torso", "arm", "arm along +x (left arm), square to the chest"),
        "neck": flange("flange_scs", "neck_yaw", sv["neck_yaw_servo"][3], "torso", "head", "head straight down"),
    }

    # masses: outer volume x FILL + servos + blade
    solids = pieces(torso, arm, head, joints, Z_ROLL)
    blade = UP / "ref/blade.stl"
    mass = {n: [(m.surface_area() * SKIN * 1.15e-3, centre(m))] for n, m in solids.items()}
    if blade.exists():
        b = load(blade); b = b if bounds(b)[1, 0] < 5 else add([q for q in b.decompose() if bounds(q)[1, 0] < 5])
        cuff = [q for q in load(UP / "ref/cuff.stl").decompose() if bounds(q)[1, 0] < 5] if (UP / "ref/cuff.stl").exists() else []
        b = add([b, *cuff])
        mass["forearm"].append((b.volume() * 1.15e-3, centre(b))); blade_note = f"ref/blade.stl{' and cuff.stl' if cuff else ''}, {b.volume() / 1000:.1f} cm3 solid resin"
    else:
        mass["forearm"].append((8.0, np.array([-105, -25, 325.0]))); blade_note = "8 g assumed, ref/blade.stl was not there"
    for n, (kind, body, *_q) in sv.items():
        if body != "pelvis":
            mass[body].append((SERVO[kind]["mass_g"], (np.asarray(_q[1]) @ [-16, 0, 5.8, 1])[:3]))
    one = {k: (sum(m for m, _ in v), sum(m * np.asarray(c) for m, c in v) / sum(m for m, _ in v)) for k, v in mass.items()}
    loads = {}
    Q = [dict(crunch=c, shoulder_pitch=p, shoulder_roll=ro, elbow=e, neck_pitch=n) for c in (-25, 0, 15) for p in (-20, 0, 45, 90) for ro in (0, 45, 90) for e in (-90, 0, 40, 70) for n in (-20, 20)]
    hang = [q for q in Q if q["shoulder_pitch"] == 0 and q["shoulder_roll"] == 0]
    for n, j in joints.items():
        if not j["servo"]:
            continue
        t, q = max(((abs(gravity(joints, one, n, q)), q) for q in Q), key=lambda v: v[0])
        s_ = SERVO[sv[j["servo"]][0]]
        loads[n] = dict(static_kgcm=round(t, 2), at={k: v for k, v in q.items() if v}, arms_down_kgcm=round(max(abs(gravity(joints, one, n, q)) for q in hang), 2), rated_kgcm=s_["rated_kgcm"], stall_kgcm=s_["stall_kgcm"], share_of_rated=round(t / s_["rated_kgcm"], 2))
        radius = {"waist_yaw": 8.9, "shoulder_pitch": 8.9, "neck_yaw": 8.4}.get(n)
        if radius:
            loads[n]["pin_force_at_stall_N"] = round(s_["stall_kgcm"] * 98.07 / (2 * radius), 1)
    prefix = lambda b: "" if b == "pelvis" else {"abdomen": "t_", "chest": "t_", "neck": "h_", "head": "h_"}.get(b, "a_")
    out_joints = {n: dict(j, servo=j["servo"] and prefix(sv[j["servo"]][1]) + j["servo"]) for n, j in joints.items()}
    f = lambda c, p, e=0: round(gravity(joints, one, "crunch", dict(crunch=c, shoulder_pitch=p, elbow=e)), 2)
    loads["crunch"]["load_by_angle"] = {"crunch": [-25, -12, 0, 8, 15], "arms down": [f(c, 0) for c in (-25, -12, 0, 8, 15)], "both arms forward 90": [f(c, 90) for c in (-25, -12, 0, 8, 15)], "both arms back 20": [f(c, -20) for c in (-25, -12, 0, 8, 15)]}
    contract = {
        "status": "proposal; gate.py --lock locks it", "locked": False, "written": datetime.datetime.now().isoformat(timespec="minutes"), "units": "mm, deg, g, kg cm, N",
        "frame": "world of lower-body/out: x to the robot's right, y front, z up, straight pose. LEFT side (x < 0) is built; right = mirror image x -> -x",
        "servo_frame": "column vectors of 'matrix': x = along the shaft to the output, y = open side of the cradle, z = along the case to its long side; origin = tip of the spline. Same as common/joints.py: joints.move(part, matrix)",
        "outer": str(src.relative_to(ROOT)).replace("\\", "/"),
        "names": {
            "folders": {"torso": "docs/R&D/upper-body/torso/out", "arm": "docs/R&D/upper-body/arm/out", "head": "docs/R&D/upper-body/head/out"},
            "prefix": {"torso": "t_", "arm": "a_", "head": "h_"},
            "rule": "every part name, STL file, ref and build-step name of a module starts with its prefix (t_chest_core, a_roll_servo, h_skull_frame). Bodies and joints carry NO prefix: they are the common names below. No part of lower-body/out starts with t_, a_ or h_",
            "bodies": ["pelvis", "abdomen", "chest", "neck", "head", "shoulder", "upper_arm", "arm_lower", "forearm", "hand"], "right_side": "R_<part>, R_<body>, R.<joint> are made by the checker"},
        "joints": out_joints,
        "elbow_note": "the plan asks -90 to 70 (range of the old model, axis pointing to +x). Plus is the natural bend, minus is backward. If armour must give way, save the plus side first",
        "servos": {prefix(b) + n: dict(type=k, body=b, joint=j, matrix=r(M, 6), tip=r(np.asarray(M)[:3, 3]), ears="on" if e else "cut off flush", note=t, cover=cv) for n, (k, b, j, M, e, t, cv) in sv.items()},
        "servo_count": {"torso": "crunch 1, shoulder pitch 2, neck yaw 1", "head": "neck pitch 1", "arms": "roll, elbow, wrist: 3 each", "sum_above_pelvis": 11, "with_waist": 12, "robot": 22, "note": "the brief says 13 above the waist, its own list gives 12; 12 + 10 in the legs = 22"},
        "clearance_mm": {"moving shell": 1.95, "fixed single shell": 1.15, "shell with an overlay": 2.2, "with cradle wall": 2.8, "servo to servo": 1.0, "border gap": GAP},
        "flanges": flanges,
        "borders": {
            "torso-arm": dict(point=list(SHOULDER), axis=[1, 0, 0], r_step=R_DRUM, torso_x_inside=X_IN, arm_x_inside=X_IN - GAP, torso_x_outside=X_OUT, arm_x_outside=X_OUT - GAP,
                              rule="surface of revolution about the pitch axis: within r_step the chest ends at x torso_x_inside, further out at torso_x_outside. Pad, yoke and arm stay on the outer side, so the arm swings at roll 0 with the gap everywhere"),
            "torso-head": dict(axis_point=[0, NECK_Y, YAW_TIP], axis=[0, 0, 1], plane_z=YAW_TIP, r_neck=R_NECK, r_collar=R_COLLAR, collar_top_z=Z_COLLAR,
                               rule="neck column r <= r_neck above plane_z turns with yaw only; inside r_collar the chest ends at plane_z; jaw and helmet nod too and are hollow where the neck passes; the chest is cut by the sweep of the helmet over yaw x pitch plus the gap. territory-head.stl holds two bodies: neck and helmet"),
            "torso-pelvis": dict(plane_z=WAIST[2], torso_from_z=WAIST[2] + GAP, rule="torso above; only the waist flange reaches down to the horn")},
        "avoid": [{"pose": {"shoulder_pitch": [-20, 50], "shoulder_roll": [75, 90], "elbow": [-40, -3]}, "why": BLADE}, {"pose": {"shoulder_pitch": [50, 90], "shoulder_roll": [65, 90], "elbow": [-45, 8]}, "why": BLADE},
                  {"pose": {"shoulder_pitch": [50, 90], "shoulder_roll": [40, 65], "arm_twist": [15, 45], "elbow": [-30, -3]}, "why": BLADE}],
        "fallback": {
            "crunch": "the rated 1.5 kg cm is kept only with both arms hanging and the elbows at 0 to 70 (at most 1.1); hanging arms with the elbows bent back to -90 reach 2.0 (see loads); with both arms stretched forward or back it reaches 1.8 to 2.5 kg cm (56 % of stall): short moves only, no holding. No other servo is allowed by the brief",
            "elbow": "servo in the upper arm, 16.7 mm higher, with one gear pair (proposal frame-first)", "wrist": "shaft parallel to the forearm line, 4 to 5 mm beside it (3.6 to 3.9 mm clear)",
            "shoulder flange": "flange_sts_spline is 2.6 mm shorter than flange_sts_horn"},
        "decisions_G0": {
            "elbow": "DECIDED direct drive, no gear pair: case 1.69 mm under the outer surface (needs 1.15), load 42 % of rated. Axis moved 21 mm down and 8 mm out to the round disc of the pictures; the discs are horn plate and rear bearing and stand 2 to 3 mm out of the soft solid",
            "wrist": "DECIDED tilt, not shift: axis 5.9 deg off the forearm line = servo shaft, 3.93 mm clear (needs 1.15), hand drive straight. The plastic ears of this SCS0009 are cut off flush (ears on leave 0.9 mm): a change to a bought part, same type",
            "armpit": "DECIDED x -49 (x -44 within 34 mm of the pitch axis), not deeper: least roll is already 0 at every forward angle, and each deeper cut only shows more in the pictures (see CONTRACT.md)",
            "roll axis": "moved 8.3 mm out and 8.9 mm down against the old model, so that servo, plates and the pitch flange fit under the pad", "neck": "axis at y 0: the corrected solid leaves -0.2 mm at y 5 and 4.75 at y 0"},
        "territory": {n: f"contract/territory-{n}.stl" for n in ("torso", "arm", "head")}, "territory_info": info,
        "roll_split_z": Z_ROLL, "limits_deg": {n: {"range": list(v)} for n, v in LIMITS.items()},
        "least_angle": [{"joint": "shoulder_roll", "against": "shoulder_pitch", "at": [-20, 0, 20, 45, 70, 90], "least": [0, 0, 0, 0, 0, 0]}, SPREAD, NOD],
        "accepted": {"crunch": "G0: load over the rated value outside the table hold; short moves only (at most 57 % of stall)"},
        "hold": {"crunch_from_to_by_shoulder_pitch": hold(joints, one), "rule": "crunch angles that may be HELD at rated torque, both arms alike, elbows 0 to 70; elsewhere pass through only, no standing still"},
        "checker_stopgap": {"why": "the checker knows least_angle but not avoid; this row (roll 40 and more: elbow at least 9) keeps out of all three avoid boxes and costs the straight arm raised sideways", "least_angle": {"joint": "elbow", "against": "shoulder_roll", "at": [0, 39, 40, 90], "least": [-90, -90, 9, 9]}},
        "faces": FACES, "waist_ring": RING,
        "visible_frame": {
            "torso": ["dark drum behind the shoulder border (x -44, r < 34)", "open spine between the back plates", "side rods and dark core of the abdomen", "collar inside and neck base"],
            "arm": ["yoke rim between chest and pad", "arm below the pad with cylinders and wires", "both round elbow discs = horn plate and rear bearing of the elbow servo; they stand out of the arm outline by design", "wrist between cuff and hand", "finger joints"],
            "head": ["neck column with rods and wires", "dark visor recess", "ear discs over the pitch axis"]},
        "cables": cables(), "masses_g": {k: round(m, 1) for k, (m, _) in one.items()}, "mass_centres": {k: r(c, 1) for k, (_, c) in one.items()},
        "mass_method": f"outer surface x {SKIN:.2f} mm of resin 1.15 (measured on the finished leg, plus 10 %) + servos (STS3032 20 g, SCS0009 13 g) + blade: {blade_note}; ESTIMATE", "loads": loads}
    (HERE / "contract.json").write_text(json.dumps(contract, indent=1, ensure_ascii=False), encoding="utf8")
    for n, q in loads.items():
        print(n, q)
    print({k: round(m, 1) for k, (m, _) in one.items()})


def cables():
    """Space kept free: round channels d 4.5 (3 wires; the 3-pin plug, 1.25 mm pitch, goes through before the part is closed). World mm, left side."""
    return {"d": 4.5, "wires": 3, "plug": "3-pin in-line, 1.25 mm pitch, type not chosen", "slack_mm": 40, "note": "one bus: every servo passes it on. 40 mm loop at each joint. Moving joints: the wire crosses near the axis",
            "paths": {
                "spine": {"body": "chest", "points": [[0, -20, 327], [0, -33, 350], [0, -33, 385], [0, -27, 397]], "note": "open spine of the back; behind the neck servo"},
                "belly": {"body": "abdomen", "points": [[0, -14, 293], [0, -14, 312], [0, -18, 320]], "note": "from the pelvis behind the waist flange, behind the crunch servo"},
                "shoulder": {"body": "chest", "points": [[0, -33, 358], [-22, -34, 356], [-41, -25, 356]], "note": "below and behind the pitch servo; leaves the chest through the open face of the drum, r 25 from the pitch axis"},
                "yoke": {"body": "shoulder", "points": [[-46.8, -23, 357], [-56, -26, 354.5], [-68, -20, 351]], "note": "behind the roll servo, then down through the middle of the twist ring"},
                "upper arm": {"body": "arm_lower", "points": [[-69, -17, 348], [-72, -30, 338], [-78, -36, 325]], "note": "rear of the upper arm, where the pictures show hoses"},
                "forearm": {"body": "forearm", "points": [[-91, -31, 291], [-94, -27, 282]], "note": "to the wrist servo; the servo end faces the elbow"},
                "neck": {"body": "neck", "points": [[0, -9.5, 412], [0, -9.5, 424]], "note": "rear edge of the neck column, shown as a hose in the pictures"}}}


if __name__ == "__main__":
    main()
