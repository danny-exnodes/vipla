"""Input for the motion simulation: writes out/kinematics.json from the frame files and out/stl/manifest.json. Straight pose = zero of every joint.

    "$VIPLA_PY" kinematics.py            # run after assemble.py
World mm, LEFT leg, mean concept stance (z up, y front, x to the robot's right). Right leg: mirror x (axis directions: mirror the point, and
negate y and z of the direction for the same sign of rotation)."""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402

import frame_lower as FL  # noqa: E402
import frame_upper as FU  # noqa: E402
from kit import F_ankle, F_foot, F_leg, pt  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "out"
K = FU.Fk
r3 = lambda v: np.round(np.asarray(v, float).ravel(), 4).tolist()
P = lambda F, p: pt(F, np.asarray(p, float)).ravel()
D = lambda F, d: F[:3, :3] @ np.asarray(d, float)

# ------------------------------------------------------------------ rigid bodies
BODIES = {"thigh": "thigh", "knee_block": "between the two knee axes, turns half the knee angle", "shin": "shin", "ankle_cross": "turns about the pitch axis", "foot": "turns about the roll axis on the cross",
          "servo_knee": "fixed to the thigh", "horn_knee": "turns about the knee servo shaft", "rod_knee": "link between horn and block", "servo_ankle_upper": "fixed to the shin", "servo_ankle_lower": "fixed to the shin",
          "horn_ankle_upper": "turns about its shaft", "horn_ankle_lower": "turns about its shaft", "rod_ankle_upper": "ball to ball", "rod_ankle_lower": "ball to ball"}
# sliding covers of the knee (knee_slide.py)
BODIES |= {"front_slide": "front plate of the thigh, slides straight down on the thigh, pulled by the knee block", "slide_wire": "wire between knee block and front plate"}
SAME = {"block": "knee_block", "ankle": "ankle_cross"}


def body(p):
    if p["link"] == "core":                                  # the zone files use one word for both middle bodies
        return {"knee": "knee_block", "foot": "ankle_cross"}[p["zone"]]
    return SAME.get(p["link"], p["link"])


# ------------------------------------------------------------------ joints
xk = D(K, [1, 0, 0])
joints = {
    "hip_pitch": dict(parent="pelvis", child="thigh", point=r3(P(FU.F_HIP, [0, 0, 0])), axis=r3(D(FU.F_HIP, [1, 0, 0])), status="ASSUMED: servo STS3032 in the pelvis, not designed. Point = outer face of the hip disc; horn face 9.7 further in",
                      servo_case_direction="case hangs along -Y of the hip frame as in ghosts() of frame_upper.py; the notch in thigh_inner_black fits the straight pose only"),
    "knee_upper": dict(parent="thigh", child="knee_block", point=r3(P(K, [0, *FU.U])), axis=r3(xk)),
    "knee_lower": dict(parent="knee_block", child="shin", point=r3(P(K, [0, *FU.L])), axis=r3(xk), coupling="gear 12:12, module 1, on thigh and shin: angle(knee_lower) = angle(knee_upper), knee flexion = sum"),
    "ankle_pitch": dict(parent="shin", child="ankle_cross", point=r3(P(F_ankle, [0, 0, 0])), axis=r3(D(F_ankle, [1, 0, 0]))),
    "ankle_roll": dict(parent="ankle_cross", child="foot", point=r3(P(F_ankle, [FL.XC, 0, FL.Z_ROLL])), axis=r3(D(F_ankle, [0, 1, 0]))),
    "knee_servo_shaft": dict(parent="thigh", child="horn_knee", point=r3(P(K, [FU.X_HORN, *FU.S])), axis=r3(xk)),
}
pb, ph = P(K, [FU.X_HORN, *FU.PB]), P(K, [FU.X_HORN, *FU.PH])
rods = {"knee_link": dict(body="rod_knee", drives="knee_upper", on_horn=r3(ph), on_block=r3(pb), length=round(FU.LINK, 3), crank_radius=FU.CRANK, lever_on_block=FU.ARM,
                          note="planar four-bar in the plane square to the knee axes; both pins parallel to them")}
for s, n in ((FL.UP, "upper"), (FL.LO, "lower")):
    a, b = (P(F_leg, q) for q in FL.rod_ends(s))
    c = P(s.F, [0, FL.SV["shaft"], FL.EYE_H])
    ax = D(s.F, [0, 0, 1])
    joints[f"ankle_servo_{n}_shaft"] = dict(parent="shin", child=f"horn_ankle_{n}", point=r3(c), axis=r3(ax))
    rods[f"ankle_rod_{n}"] = dict(body=f"rod_ankle_{n}", ball_on_horn=r3(a), ball_on_foot=r3(b), length=round(float(np.linalg.norm(a - b)), 3), crank_radius=FL.R_CRANK, ball=FL.D_BALL)
    assert abs(np.linalg.norm(a - c) - FL.R_CRANK) < 1e-6 and abs((a - c) @ ax) < 1e-6
assert abs(np.linalg.norm(pb - ph) - FU.LINK) < 1e-6

# what a small positive turn does, computed: movement of a test point for +1 rad about 'axis' (right-hand rule)
toe, ankle = P(F_foot, [0, 60, 5]), P(F_ankle, [0, 0, 0])
for n, q, what in (("hip_pitch", ankle, "ankle"), ("knee_upper", ankle, "ankle"), ("knee_lower", ankle, "ankle"), ("ankle_pitch", toe, "toe tip"), ("ankle_roll", P(F_foot, [15, 0, 0]), "outer edge of the sole")):
    v = np.cross(joints[n]["axis"], q - np.array(joints[n]["point"]))
    k = int(np.abs(v).argmax())
    joints[n]["positive_turn_moves"] = f"{what} to {['the right +x', 'the front +y', 'up +z'][k] if v[k] > 0 else ['the left -x', 'the rear -y', 'down -z'][k]}"

# ------------------------------------------------------------------ limits known before any motion check
u, crank = math.radians(FU.ARM_DEG), math.radians(FU.CRANK_DEG)


def block_angle(h):
    """Knee-block angle (deg) for a turn of the horn (deg), solved on the four-bar."""
    H = FU.S + FU.CRANK * np.array([math.cos(crank + math.radians(h)), math.sin(crank + math.radians(h))])
    d = H - FU.U
    R = np.hypot(*d)
    c = (R * R + FU.ARM ** 2 - FU.LINK ** 2) / (2 * R * FU.ARM)
    return math.degrees(math.atan2(d[1], d[0]) - math.acos(c) - u) if abs(c) <= 1 else None


dead = min(v for h in np.arange(-150, 0, 0.1) if (v := block_angle(h)) is not None)       # deepest bend the four-bar reaches
table = {h: None if (v := block_angle(h)) is None else round(v, 2) for h in range(-150, 151, 10)}
assert abs(block_angle(0)) < 1e-6
if __name__ == "__main__":
    sliders = json.loads((OUT / "knee-slide.json").read_text(encoding="utf-8"))["sliders"]     # written by knee_slide.py
    man = json.loads((OUT / "stl/manifest.json").read_text(encoding="utf-8"))["parts"]
    members = {b: [] for b in BODIES}
    for q in man:
        members[body(q)].append(q["name"])
    assert sum(map(len, members.values())) == len(man)
    doc = dict(
        frame="world mm, left leg, mean concept stance; z up, y front, x to the robot's right; right leg = mirror image", zero="all angles are 0 in the saved straight pose",
        sign="right-hand rule about 'axis' in world coordinates", joints=joints, rods=rods, sliders=sliders, bodies={b: dict(what=w, parts=members[b]) for b, w in BODIES.items()},
        knee_drive=dict(horn_deg_to_block_deg=table, note=f"geometry of the four-bar only, knee flexion = 2 x block angle; angles counted in the y-z plane of the knee frame from front towards up; bending the knee (foot to the rear) = NEGATIVE angles, at most {dead:.1f} for the block = {-2 * dead:.1f} deg of knee flexion before the four-bar reaches its dead point. No collision was tested"),
        knee_axis_distance=FU.P_KNEE, frames=dict(knee=np.round(K, 5).tolist(), ankle=np.round(F_ankle, 5).tolist(), foot=np.round(F_foot, 5).tolist(), leg=np.round(F_leg, 5).tolist(), hip=np.round(FU.F_HIP, 5).tolist(), note="local X outer, Y front, Z up; determinant -1"),
        flexible=["servo cables (centre lines in CABLE of frame_upper.py and frame_lower.py)"],
        open=["hip servo, hip roll and hip yaw are not defined", "the shells were fitted for the straight pose only and will collide in motion", "print tolerances and gear play are not modelled"])
    (OUT / "kinematics.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    for n, j in joints.items():
        print(j.get("positive_turn_moves", ""), f"{n:26s} {j['parent']:>11s} -> {j['child']:18s} {j['point']}  {j['axis']}")
    for n, q in rods.items():
        print(n, q["length"])
    print({b: len(v) for b, v in members.items()}, table)
