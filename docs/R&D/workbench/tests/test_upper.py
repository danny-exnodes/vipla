"""Waist, crunch, neck and arms: joints that exist once, tables of angles, load over whole chains; and the roll rule of each leg by itself. A robot of blocks on the joint centres of the upper body."""
import json
import time
import types

import manifold3d as mf
import numpy as np
import pytest
from conftest import HERE, write_stl
from scipy.spatial.transform import Rotation

from wb import checks, load
from wb.kin import Mechanism
from wb.model import Model
from wb.pairs import Engine

JOINTS = {  # name: (parent, child, point, axis, range, servo)
    "waist_yaw": ("pelvis", "abdomen", (0, 7.58, 289.5), (0, 0, 1), (-30, 30), None), "crunch": ("abdomen", "chest", (0, 7.58, 323.5), (1, 0, 0), (-25, 15), "crunch_servo"),
    "neck_yaw": ("chest", "neck", (0, 6, 404.5), (0, 0, 1), (-60, 60), None), "neck_pitch": ("neck", "head", (0, 6, 436), (1, 0, 0), (-20, 20), "neck_servo"),
    "shoulder_pitch": ("chest", "shoulder", (-43.7, -8.3, 374.4), (1, 0, 0), (-20, 90), "shoulder_servo"), "shoulder_roll": ("shoulder", "upper_arm", (-57.7, -20.3, 378.4), (0, 1, 0), (0, 90), None),
    "elbow": ("upper_arm", "forearm", (-74.2, -20.1, 327.5), (1, 0, 0), (-90, 70), None)}
BLOCKS = {  # part: (body, copies, low corner, high corner, text)
    "pelvis_block": ("pelvis", 1, (-20, -8, 270), (20, 22, 288), "resin"), "abdomen_block": ("abdomen", 1, (-20, -8, 291), (20, 22, 312), "resin"),
    "crunch_servo": ("abdomen", 1, (-10, 0, 313), (10, 12, 320), "Feetech STS3032"), "chest_block": ("chest", 1, (-38, -15, 336), (38, 25, 395), "resin"),
    "shoulder_servo": ("chest", 2, (-41, -14, 365), (-38.2, -2, 385), "Feetech STS3032"), "neck_block": ("neck", 1, (-6, 0, 398), (6, 12, 425), "resin"),
    "neck_servo": ("head", 1, (-10, 0, 428), (10, 12, 445), "Feetech SCS0009"), "head_block": ("head", 1, (-18, -14, 446), (18, 26, 466), "resin"),
    "shoulder_block": ("shoulder", 2, (-57, -18, 366), (-45, 2, 383), "resin"), "upper_arm_block": ("upper_arm", 2, (-82, -28, 337), (-62, -12, 375), "resin"), "forearm_block": ("forearm", 2, (-84, -28, 240), (-70, -12, 325), "resin")}


def robot(root, more=None, joints=JOINTS, **kin):
    """Model of the blocks and `more`; kin: further keys of kinematics.json"""
    parts = {**BLOCKS, **(more or {})}
    (root / "stl").mkdir(parents=True, exist_ok=True)
    for n, (_, _, lo, hi, _) in parts.items():
        q = mf.Manifold.cube(tuple(np.subtract(hi, lo).astype(float))).translate(tuple(map(float, lo))).to_mesh()
        write_stl(root / f"stl/{n}.stl", np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)])
    (root / "manifest.json").write_text(json.dumps(dict(parts=[dict(name=n, file=f"{n}.stl", copies=c, kind="frame", what=w) for n, (_, c, _, _, w) in parts.items()])), encoding="utf-8")
    J = {n: dict(parent=p, child=c, point=o, axis=a, **({"servo": s} if s else {})) for n, (p, c, o, a, _, s) in joints.items()}
    d = dict(joints=J, bodies={b: dict(parts=[n for n, p in parts.items() if p[0] == b]) for b in {p[0] for p in parts.values()}}, limits_deg={n: dict(range=joints[n][4]) for n in J},
             sides=dict(middle=[n for n, p in parts.items() if p[1] == 1]))
    (root / "kinematics.json").write_text(json.dumps(d | kin), encoding="utf-8")
    return Model.load(root, root.parent / "cache")


def turn(p, joint, deg):
    """Point p turned about a joint, without the code under test"""
    o, a = map(np.array, JOINTS[joint][2:4])
    return Rotation.from_rotvec(np.radians(deg) * a).apply(np.array(p, float) - o) + o


def cube(p, r=3):
    return tuple(np.round(np.array(p) - r, 3).tolist()), tuple(np.round(np.array(p) + r, 3).tolist())


def at(T, body, p):
    return T[body][:3, :3] @ p + T[body][:3, 3]


def pairs(contacts):
    return {frozenset((c["a"], c["b"])) for c in contacts}


# ------------------------------------------------------------------ joints that exist once
def test_waist_and_crunch_turn_both_arms_the_same_way(tmp_path):
    """If the crunch existed left and right, the right arm would leave the chest."""
    m = robot(tmp_path / "m")
    k = Mechanism(m.kin)
    assert set(k.joints) == {"waist_yaw", "crunch", "neck_yaw", "neck_pitch", *(f"{s}.{j}" for s in "LR" for j in ("shoulder_pitch", "shoulder_roll", "elbow"))}
    T = k.pose({"waist_yaw": 30, "crunch": 15, "neck_yaw": 30})
    for x, body in ((1, "shoulder"), (-1, "R_shoulder")):
        p = np.array(JOINTS["shoulder_pitch"][2]) * (x, 1, 1)
        want = turn(turn(p, "crunch", 15), "waist_yaw", 30)
        assert np.allclose(at(T, "chest", p), want, atol=1e-6) and np.allclose(at(T, body, p), want, atol=1e-6)
    assert not {"R_chest", "R_head", "R_abdomen"} & set(T) and m.body_of("R_shoulder_servo") == "chest" and m.body_of("R_forearm_block") == "R_forearm"
    assert np.allclose(k.pose({"neck_yaw": 30})["R_shoulder"], np.eye(4))


def test_a_file_can_say_which_joints_exist_once():
    two = dict(sides="both", bodies={}, limits_deg=dict(a=dict(range=[0, 90])), joints=dict(a=dict(parent="base", child="arm", point=[0, 0, 0], axis=[0, 1, 0])))
    assert set(Mechanism(two).joints) == {"a"}
    two["joints"]["a"]["once"] = False
    assert set(Mechanism(two).joints) == {"L.a", "R.a"}
    two["joints"]["a"].update(point=[-5, 0, 0], once=True)
    assert set(Mechanism(two).joints) == {"a"}
    two["joints"]["b"] = dict(parent="elsewhere", child="hand", point=[-5, 0, 0], axis=[0, 1, 0], once=True)      # sits on a body of the arm, which exists twice
    two["joints"]["c"] = dict(parent="base", child="elsewhere", point=[-5, 0, 0], axis=[0, 1, 0])
    with pytest.raises(ValueError, match="exist once"):
        Mechanism(two)


def test_carried_bodies_and_one_angle_for_two_joints():
    kin = dict(joints=dict(a=dict(parent="base", child="arm", point=[0, 0, 0], axis=[0, 0, 1]), b=dict(parent="arm", child="hand", point=[10, 0, 0], axis=[0, 0, 1])), bodies=dict(plate={}), carried=dict(plate="hand"),
               limits_deg=dict(bend=dict(range=[0, 90], drives=dict(a=0.5, b=0.5)), a=dict(range=[0, 90], sign=-1)))
    T = Mechanism(kin).pose({"bend": 90})
    assert np.allclose(at(T, "hand", np.array([10, 0, 0])), [10 * 2 ** -.5, 10 * 2 ** -.5, 0]) and np.allclose(T["hand"][:3, 0], [0, 1, 0]) and np.allclose(T["plate"], T["hand"])
    assert np.allclose(Mechanism(kin).pose({"a": 90})["arm"][:3, 0], [0, -1, 0])


# ------------------------------------------------------------------ poses the software keeps out of
def test_least_angle_is_measured_and_used(tmp_path):
    """A block at the chest that the hanging arm meets at 45 degrees forward: seen without the table, free with the table that `wb.py least` measures."""
    planted = dict(planted=("chest", 2, *cube(turn((-74, -20, 262), "shoulder_pitch", 45)), "resin"))
    m = robot(tmp_path / "m", planted)
    with Engine(m, 2, store=tmp_path / "s") as e:
        rows = checks.least_table(e, "shoulder_roll", "shoulder_pitch", 15)
        swing = [{"L.shoulder_pitch": v} for v in range(-20, 91, 5)]
        assert checks.excess(e, swing) and frozenset(("planted", "forearm_block")) in pairs(checks.motion(e)["contacts"])
        least = {a: r for a, r, *_ in rows}
        assert least[0] == 0 and max(least.values()) > 0
        e.mech.kin["least_angle"] = [dict(joint="shoulder_roll", against="shoulder_pitch", at=list(least), least=list(least.values()))]
        assert not checks.excess(e, [checks.lifted(e.mech, q) for q in swing])
        for level in ("quick", "full"):
            use, left_out = checks.poses(e.mech, level)
            assert left_out and all(checks.lifted(e.mech, q) == q for q in use)      # raised, not dropped
        assert any("shoulder_roll is raised to the table least_angle" in t for t in checks.untested(m, e.mech))


def test_boxes_of_avoid(tmp_path):
    """A block that the forearm meets only with the arm raised sideways and the elbow nearly straight."""
    planted = dict(planted=("chest", 2, *cube(turn((-74.2, -20.1, 262), "shoulder_roll", 90)), "resin"))
    hits = {}
    for name, elbow in dict(none=None, good=[-30, 30], small=[-5, 5]).items():
        m = robot(tmp_path / name, planted, avoid=[dict(pose=dict(shoulder_roll=[70, 90], elbow=elbow, wrist=[-5, 5]), why="planted")] if elbow else [])
        with Engine(m, 2, store=tmp_path / "s") as e:
            hits[name] = frozenset(("planted", "forearm_block")) in pairs(checks.motion(e)["contacts"])
            use, _ = checks.poses(e.mech, "quick")
            if elbow:
                inside = [q for q in use for s in ("L.", "R.") if q.get(s + "shoulder_roll", 0) >= 70 and elbow[0] <= q.get(s + "elbow", 0) <= elbow[1]]
                assert not inside and {elbow[0] - 1, elbow[1] + 1} <= {q.get("L.elbow", 0) for q in use if q.get("L.shoulder_roll", 0) >= 70}       # its borders are tried
                assert any("not tried because 'avoid' forbids it" in t and "wrist is no joint" in t for t in checks.untested(m, e.mech)) and not checks.bad_boxes(m)
    assert hits == dict(none=True, good=False, small=True)


@pytest.mark.parametrize("box,fault", [([-20, 20], "holds the straight pose"), ([20, 10], "low is above high")])
def test_a_box_that_hides_too_much_is_a_problem(tmp_path, box, fault):
    m = robot(tmp_path / "m", avoid=[dict(pose=dict(elbow=box), why="wrong")])
    with Engine(m, 1, store=tmp_path / "s") as e:
        assert [p for p in checks.report(e)["problems"] if fault in p]


def test_only_the_right_arm_hits_at_one_waist_angle(tmp_path):
    """A post on the pelvis where the right forearm comes at waist yaw 20. Were the waist mirrored for the right side, it would be hit at -20."""
    m = robot(tmp_path / "m", dict(post=("pelvis", 1, *cube(turn((74, -20, 262), "waist_yaw", 20)), "resin")))
    with Engine(m, 2, store=tmp_path / "s") as e:
        for v, want in ((20, {frozenset(("post", "R_forearm_block"))}), (-20, set())):
            assert {frozenset((c.a, c.b)) for c, _ in checks.excess(e, [{"waist_yaw": v}])} == want
        assert any("one at a time" not in t for t in checks.untested(m, e.mech)) and len(checks.upper_poses(e.mech.joints, "full")) > 300


# ------------------------------------------------------------------ load
def slope(m, mech, W, j, q, d=0.01):
    """Torque about joint j as the change of the height energy, from the poses alone"""
    E = [sum(g * (T[b][2, :3] @ c + T[b][2, 3]) for b, (g, c) in W.items()) * 1e-4 for T in (mech.pose({**q, j: q.get(j, 0) + s * d}) for s in (-1, 1))]
    return (E[1] - E[0]) / np.radians(2 * d)


def test_loads_of_the_chain_by_another_way(tmp_path):
    m = robot(tmp_path / "m")
    m.kin["joints"]["neck_pitch"]["ratio"] = 2
    mech, W = Mechanism(m.kin), load.bodies(m)
    arm = [W[b] for b in ("shoulder", "upper_arm", "forearm")]
    by_hand = sum(g * -(c - JOINTS["shoulder_pitch"][2])[2] for g, c in arm) * 1e-4                                 # arm straight forward: the distance below the shoulder becomes the lever
    assert load.torques(m, mech, {"L.shoulder_pitch": 90})["L.shoulder_pitch"]["servo_kgcm"] == pytest.approx(by_hand, abs=.002)
    rng = np.random.default_rng(3)
    for _ in range(5):
        q = {j: float(rng.uniform(*r)) for j, r in mech.joints.items()}
        got = load.torques(m, mech, q, W)
        assert set(got) == {"crunch", "neck_pitch", "L.shoulder_pitch", "R.shoulder_pitch"}
        for j, t in got.items():
            assert t["kgcm"] == pytest.approx(slope(m, mech, W, j, q), abs=.0015) and t["servo_kgcm"] == pytest.approx(abs(t["kgcm"]) / (2 if j == "neck_pitch" else 1), abs=.001)


@pytest.fixture
def few(monkeypatch):
    monkeypatch.setattr(load, "FEW", 100)                    # the searches in this process, where they can be counted


def by_chance(m, W, number=1500):
    """{servo: largest load of so many poses, half of the angles at an end of their range}, each pose climbed on a little"""
    mech, rng = Mechanism(m.kin), np.random.default_rng(4)
    ends, names, out = np.array(list(mech.joints.values()), float), list(mech.joints), {}
    for _ in range(number):
        x = np.where(rng.random(len(ends)) < .5, ends[np.arange(len(ends)), rng.integers(2, size=len(ends))], rng.uniform(*ends.T))
        for s, t in load.torques(m, mech, dict(zip(names, x)), W).items():
            out[s] = max(out.get(s, 0), t["servo_kgcm"])
    return out


def test_largest_load_after_a_changed_mass(tmp_path, few):
    """The result does not hang on what was calculated before, it is quick, and no pose found by chance gives 2 % more."""
    m = robot(tmp_path / "m")
    W = load.bodies(m)
    heavy = {b: (g * (1.5 if b.endswith("forearm") else 1), c) for b, (g, c) in W.items()}
    with Engine(m, 2, store=tmp_path / "s") as e:
        light, start = load.largest(e, W), time.process_time()
        got = load.largest(e, heavy)
        assert time.process_time() - start < 5
        assert load.largest(e, W) == light
    with Engine(m, 2, store=tmp_path / "empty") as e:
        assert load.largest(e, heavy) == got
    assert got["L.shoulder_pitch"][0]["servo_kgcm"] > light["L.shoulder_pitch"][0]["servo_kgcm"]
    chance, mech = by_chance(m, heavy), Mechanism(m.kin)
    for s, (t, q) in got.items():                            # the pose really gives that load
        assert load.torques(m, mech, q, heavy)[s]["servo_kgcm"] == pytest.approx(t["servo_kgcm"], abs=.0011)
        assert chance[s] <= t["servo_kgcm"] * 1.02 + .001 and chance[s] > 0


HAND = dict(BLOCKS, hand_block=("hand", 2, (-84, -28, 215), (-70, -12, 238), "resin"))
WRIST = {"wrist": ("forearm", "hand", (-77, -20, 239), (1, 0, 0), (-80, 80), "forearm_servo")}


def test_the_load_of_the_trunk_counts_every_arm_and_the_head(tmp_path, few):
    """Only the longest chain was bent with the crunch: the other arm and the head hung straight, up to a third too little."""
    m = robot(tmp_path / "m", more={"hand_block": HAND["hand_block"], "forearm_servo": ("forearm", 2, (-82, -26, 228), (-72, -14, 238), "Feetech SCS0009")}, joints=JOINTS | WRIST)
    W = load.bodies(m)
    for b in ("head", "neck", "hand", "R_hand"):
        W[b] = 120.0, W[b][1]
    with Engine(m, 2, store=tmp_path / "s") as e:
        got = load.largest(e, W)
    q = got["crunch"][1]
    assert {"L.shoulder_pitch", "R.shoulder_pitch", "neck_pitch"} <= set(q)
    for s, v in by_chance(m, W, 3000).items():
        assert v <= got[s][0]["servo_kgcm"] * 1.02 + .001, s


@pytest.mark.parametrize("drives", [None, {"crunch": .5}, {"crunch": -2}])
def test_the_torque_does_not_hang_on_how_the_angle_is_counted(tmp_path, few, drives):
    """An angle that turns its joint by a half showed half the torque; the servo holds the same weight."""
    m = robot(tmp_path / "m")
    if drives:
        m.kin["limits_deg"]["crunch"] = dict(range=sorted(v / drives["crunch"] for v in (-25, 15)), drives=drives)
    with Engine(m, 2, store=tmp_path / "s") as e:
        got = load.largest(e, load.bodies(m))["crunch"][0]["servo_kgcm"]
    m = robot(tmp_path / "plain")
    with Engine(m, 2, store=tmp_path / "s2") as e:
        assert got == pytest.approx(load.largest(e, load.bodies(m))["crunch"][0]["servo_kgcm"], rel=.002, abs=.0011)


def test_servo_of_a_coupled_joint(tmp_path, few):
    """One angle, two hinges: with a servo on each, each holds what hangs on it; with one servo, that one holds both."""
    m = robot(tmp_path / "m")
    m.kin["limits_deg"]["bow"] = dict(range=[-20, 20], drives={"crunch": 1, "neck_pitch": 1})
    for n in ("crunch", "neck_pitch"):
        del m.kin["limits_deg"][n]
    mech = Mechanism(m.kin)
    assert load.shared(mech, "crunch") == {"crunch": 1} and load.shared(mech, "neck_pitch") == {"neck_pitch": 1}
    del m.kin["joints"]["neck_pitch"]["servo"]
    assert load.shared(Mechanism(m.kin), "crunch") == {"crunch": 1, "neck_pitch": 1}
    m.kin["limits_deg"]["nod"] = dict(range=[-5, 5], drives={"neck_pitch": 1})
    with Engine(m, 1, store=tmp_path / "s") as e:
        t = checks.torques(e, "quick")
    assert "crunch" not in t["servos"] and any("servo crunch_servo on joint crunch: the same angle also turns a joint without a servo" in x for x in t["not_tested"])


def test_servo_name_that_is_not_there_is_named(tmp_path):
    m = robot(tmp_path / "m", joints={**JOINTS, "elbow": (*JOINTS["elbow"][:5], "elbow_servo")})
    with Engine(m, 1, store=tmp_path / "s") as e:
        assert "load: joint elbow names the servo elbow_servo, which is not in manifest.json, so its load is not calculated" in checks.torques(e, "quick")["not_tested"]


# ------------------------------------------------------------------ poses
def test_joints_outside_the_combined_poses_are_bent_in_pairs_and_named(tmp_path):
    """wrist and finger hit each other only when both are bent. Each alone was tried, and the report was silent."""
    J = {"wrist": ("pelvis", "palm", (0, 0, 0), (1, 0, 0), (-10, 10), None), "finger": ("palm", "tip", (0, 0, 20), (1, 0, 0), (0, 40), None)}
    k = dict(joints={n: dict(parent=p, child=c, point=o, axis=a) for n, (p, c, o, a, _, _) in J.items()}, limits_deg={n: dict(range=v[4]) for n, v in J.items()})
    mech = Mechanism(k)
    assert checks.loners(mech) == {"finger": [40], "wrist": [-10, 10]}
    assert {"wrist": -10, "finger": 40} in checks.poses(mech, "quick")[0]
    m = types.SimpleNamespace(parts={}, bad=[], notes=[], missing=[], kin=k, order=None, solids={})
    assert any("finger, wrist: bent together with one other joint" in t for t in checks.untested(m, mech))


def test_no_pose_beyond_the_limits(lower):
    """The poses were made for the first leg: knee 90 and hip 45 were tried whatever the file allowed."""
    k = json.loads(json.dumps(lower.kin))
    k["limits_deg"] |= {"hip_pitch": {"range": [-5, 20]}, "knee": {"range": [0, 60]}}
    mech = Mechanism(k)
    for level in ("quick", "full"):
        out, _ = checks.poses(mech, level)
        assert all(mech.joints[j][0] <= v <= mech.joints[j][1] for q in out for j, v in q.items())
        assert any(q.get("L.knee") == q.get("R.knee") == 60 for q in out) and any(q.get("L.hip_pitch") == 20 and q.get("R.hip_pitch") == -5 for q in out)


def test_a_table_that_asks_for_more_than_the_joint_can_do_is_named(lower):
    k = json.loads(json.dumps(lower.kin))
    k.pop("both_knees_smallest_roll", None)
    k["own_side_smallest_roll"], k["limits_deg"]["hip_roll"] = OWN, {"range": [-5, 10]}
    assert "motion: the table own_side_smallest_roll asks for hip_roll 15, but its range ends at 10: poses that need more were not tried" in checks.untested(lower, Mechanism(k))


@pytest.mark.parametrize("rule", ["own_side_smallest_roll", "both_knees_alike"])
def test_the_order_of_the_columns_does_not_matter(rule):
    """np.interp needs rising angles and gives nonsense without a word otherwise: 15 became -3."""
    turned = {k: dict(hip_pitch=t["hip_pitch"][::-1], smallest_roll={n: r[::-1] for n, r in t["smallest_roll"].items()}) for k, t in OWN.items()}
    a, b = ({"limits_deg": {"hip_roll": {"range": [-5, 20]}}, rule: t if rule == checks.OWN_SIDE else t["any_ankle"]} for t in (OWN, turned))
    for kin in (a, b):
        assert [checks.smallest_roll(kin, 90, p, (1, 0)) for p in P] == [15, 8, -3]
    for knee in (0, 60, 75, 90):
        for pitch in (-10, -4, 0, 20, 45):
            assert checks.smallest_roll(a, knee, pitch) == checks.smallest_roll(b, knee, pitch) is not None


def test_both_sides_show_the_same_load_unless_they_are_different(tmp_path, few):
    m = robot(tmp_path / "m")
    with Engine(m, 2, store=tmp_path / "s") as e:
        s = checks.torques(e, "full")["servos"]
        assert s["R.shoulder_pitch"]["servo_kgcm"] == s["L.shoulder_pitch"]["servo_kgcm"] > 0 and {"crunch", "neck_pitch"} <= set(s)
        W = load.bodies(m)
        for side, other in (("L.", "R."), ("R.", "L.")):
            b = "forearm" if side == "L." else "R_forearm"
            got = load.largest(e, W | {b: (W[b][0] + 30, W[b][1])})
            assert got[side + "shoulder_pitch"][0]["servo_kgcm"] > got[other + "shoulder_pitch"][0]["servo_kgcm"] + .1
            assert got[other + "shoulder_pitch"][0]["servo_kgcm"] == pytest.approx(s["L.shoulder_pitch"]["servo_kgcm"], abs=.0011)


# ------------------------------------------------------------------ each leg by its own table
P = [-10, 0, 45]
OWN = dict(any_ankle=dict(hip_pitch=P, smallest_roll={"0": [-5, -5, -5], "60": [3, 0, -5], "90": [15, 8, -3]}), ankles_at_0=dict(hip_pitch=P, smallest_roll={"0": [-5, -5, -5], "60": [2, -1, -5], "90": [13, 7, -5]}))


@pytest.fixture
def own(lower):
    return Mechanism({**lower.kin, "own_side_smallest_roll": OWN})


def test_the_new_roll_rule_goes_before_the_old_one(lower, own):
    r = lambda *a: checks.smallest_roll(own.kin, *a)
    assert checks.roll_rule(lower.kin) == "both_knees_alike" and checks.roll_rule(own.kin) == "own_side_smallest_roll" and checks.roll_rule({}) == ""
    assert r(90, 0) == 7 and r(90, 0, (1, 0)) == 8 and r(75, -5, (0, 3)) == pytest.approx((3 + 0 + 15 + 8) / 4) and r(-1, 0) == -5 and r(95, 60) == -5
    alone = {"L.knee": 90, "L.hip_roll": 6.9}                # the other leg is straight: the old rule lets it pass, the new one does not
    assert checks.forbidden(own.kin, alone) and not checks.forbidden(own.kin, alone | {"L.hip_roll": 7}) and not checks.forbidden(lower.kin, alone)
    assert checks.needed_rolls(own.kin, {"L.knee": 90, "R.knee": 60, "R.ankle_roll": 2}) == {"L.hip_roll": 7, "R.hip_roll": 0}
    text = checks.untested(lower, own)
    assert any("own_side_smallest_roll" in t for t in text) and not any("both_knees_alike" in t for t in text)


def test_a_bent_leg_is_rolled_out_and_tried_not_left_out(own):
    for level in ("quick", "full"):
        use, left_out = checks.poses(own, level)
        assert {"L.knee": 90, "L.hip_roll": 7} in use and {"L.knee": 90} in left_out and not any(checks.forbidden(own.kin, q) for q in use)
    unequal = [q for q in use if q.get("L.knee", 0) == 90 and q.get("R.knee", 0) == 60 and not q.get("L.hip_pitch") and not q.get("R.hip_pitch")]
    assert unequal == [{"L.knee": 90, "R.knee": 60, "L.hip_roll": 7, "R.hip_roll": -1}]                                # each leg on its own border
    corner = {"knee": 90, "hip_pitch": -10, "ankle_pitch": 18, "ankle_roll": -9, "hip_roll": 15}
    assert {f"{s}.{j}": v for s in "LR" for j, v in corner.items()} in use


def test_a_table_that_lets_a_leg_cross_the_middle_is_found(lower, own):
    """The border with both legs alike tests the rule itself: 6 degrees less and the legs meet."""
    border = [q for q in checks.own_side_border(own) if q["L.knee"] == 90 and q["L.hip_pitch"] == -10 and not q.get("L.ankle_pitch")]
    low = json.loads(json.dumps(OWN))
    for t in low.values():
        t["smallest_roll"] = {k: [v - 6 for v in row] for k, row in t["smallest_roll"].items()}
    wrong = [q for q in checks.own_side_border(Mechanism({**lower.kin, "own_side_smallest_roll": low})) if q["L.knee"] == 90 and q["L.hip_pitch"] == -10 and not q.get("L.ankle_pitch")]
    with Engine(lower, 5) as e:
        assert border and not checks.excess(e, border) and checks.excess(e, wrong)


def test_command_least_prints_the_table(tmp_path):
    import subprocess
    import sys
    root = robot(tmp_path / "m", dict(planted=("chest", 2, *cube(turn((-74, -20, 262), "shoulder_pitch", 45)), "resin"))).root
    ask = lambda *a: subprocess.run([sys.executable, "-B", str(HERE.parent / "wb.py"), "least", *a, "--step", "65", "--jobs", "2"], capture_output=True, text=True, encoding="utf-8", timeout=200)
    r = ask(str(root))                                       # from -20 in steps of 65: 45 is one of them
    t = json.loads(r.stdout.splitlines()[-1])["least_angle"][0]
    assert r.returncode == 0 and t["joint"] == "shoulder_roll" and t["against"] == "shoulder_pitch" and t["least"][t["at"].index(0)] == 0 < t["least"][t["at"].index(45)]
    assert ask(str(tmp_path / "nothing")).returncode == ask(str(root), "--joint", "wing").returncode == 2
