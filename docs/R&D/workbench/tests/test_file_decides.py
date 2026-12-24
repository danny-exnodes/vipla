"""What a module file says decides, not the names in it; and what is moved along, left out or not calculated is tested or named. Each case here was once an OK without a word, a false problem or a bare KeyError."""
import copy
import json
import math
import runpy
import subprocess
import sys

import manifold3d as mf
import numpy as np
import pytest
from conftest import HERE, write_stl
from scipy.spatial.transform import Rotation
from test_order import box, pair, step

from wb import checks, load, order, vi
from wb.kin import Mechanism, NoSolution, faults
from wb.model import Model
from wb.pairs import Engine

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
SERVO = "Feetech STS3032"


def J(parent, child, point, axis, **more):
    return dict(parent=parent, child=child, point=list(map(float, point)), axis=list(axis), **more)


def build(root, parts, joints, limits, steps=None, sides=True, man=None, order=None, **kin):
    """parts: {name: (body, copies, solid, text or manifest fields)}; limits: {name: range or the whole entry}; steps: list of build-order.json, order: its other keys"""
    (root / "stl").mkdir(parents=True, exist_ok=True)
    rows = []
    for n, (body, copies, g, what) in parts.items():
        q = g.to_mesh()
        write_stl(root / f"stl/{n}.stl", np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)])
        rows.append(dict(name=n, file=f"{n}.stl", copies=copies, kind="frame", link=body) | (what if isinstance(what, dict) else dict(what=what)))
    (root / "manifest.json").write_text(json.dumps(dict(parts=rows, **(man or {}))), encoding="utf-8")
    d = dict(joints=joints, limits_deg={n: v if isinstance(v, dict) else dict(range=list(v)) for n, v in limits.items()},
             bodies={b: dict(parts=[n for n, p in parts.items() if p[0] == b]) for b in dict.fromkeys(p[0] for p in parts.values())})
    if sides:
        d["sides"] = dict(middle=[n for n, p in parts.items() if p[1] == 1])
    (root / "kinematics.json").write_text(json.dumps(d | kin), encoding="utf-8")
    if steps is not None:
        (root / "build-order.json").write_text(json.dumps(dict(order=steps, **(order or {}))), encoding="utf-8")
    return Model.load(root, root.parent / "cache")


def report(m, tmp_path, level="quick"):
    with Engine(m, 2, store=tmp_path / "store") as e:
        return checks.report(e, level)


def said(r, *words):
    """The remarks and problems of a report that hold all these words"""
    return [t for t in r["problems"] + r["not_tested"] if all(w in t for w in words)]


def met(contacts):
    return {frozenset((c["a"], c["b"])) for c in contacts}


def turned(p, at, axis, deg):
    return Rotation.from_rotvec(np.radians(deg) * np.array(axis, float)).apply(np.array(p, float) - at) + at


def around(p, r):
    return box(np.array(p) - r, np.array(p) + r)


# ------------------------------------------------------------------ names decide nothing
HIP, KNEE = np.array((-30., 0, 100)), np.array((-30., 0, 50))


@pytest.mark.parametrize("axis,ends", [((-1, 0, 0), (0, 90)), (X, (-90, 0)), (X, (-90, 5))], ids=["counted up", "counted down", "a little up as well"])
def test_a_knee_is_bent_with_the_hip_whichever_way_it_counts(tmp_path, axis, ends):
    """The shin meets the post only with the hip at -20 AND the knee bent by 90. Counted downward, the knee was combined at its straight end only."""
    foot = turned(turned((-30, 0, 8), KNEE, X, -90), HIP, X, -20)
    m = build(tmp_path / "m", dict(pelvis=("pelvis", 1, box((-10, -5, 105), (10, 5, 115)), "resin"), thigh=("thigh", 2, box((-32, -4, 55), (-28, 4, 94)), "resin"), shin=("shin", 2, box((-32, -4, 5), (-28, 4, 45)), "resin"),
                                   post=("pelvis", 2, around(foot, 2), "resin")),
              dict(hip_pitch=J("pelvis", "yoke", HIP, X), hip_roll=J("yoke", "thigh", HIP, Y), knee=J("thigh", "shin", KNEE, axis)), dict(hip_pitch=(-20, 45), hip_roll=(-5, 20), knee=ends))
    with Engine(m, 2, store=tmp_path / "store") as e:
        bent = max(ends, key=abs)
        assert not checks.excess(e, [{"L.knee": v} for v in ends if v] + [{"L.hip_pitch": -20}]) and checks.excess(e, [{"L.knee": bent, "L.hip_pitch": -20}])      # neither joint alone meets it
        assert frozenset(("shin", "post")) in met(checks.motion(e, "full")["contacts"])


@pytest.mark.parametrize("name", ["flange", "servo_knee", "servo_ankle_upper", "plate"])
def test_a_fixed_body_stays_whatever_it_is_called(tmp_path, name):
    """A body of these names went along with the thigh in every file, so the thigh could not meet it."""
    at = turned((20, 0, 0), (0, 0, 0), Z, 45)
    m = build(tmp_path / "m", dict(base=("base", 1, box((-5, -5, -20), (5, 5, -5)), "resin"), lever=("thigh", 1, box((5, -1, -1), (30, 1, 1)), "resin"), post=(name, 1, around(at, 2), "resin")),
              dict(hip_yaw=J("base", "thigh", (0, 0, 0), Z)), dict(hip_yaw=(0, 90)), sides=False)
    r = report(m, tmp_path)
    assert frozenset(("lever", "post")) in met(r["motion"]["contacts"])
    assert said(r, "nothing moves the bodies", "base", name)                      # a joint may be missing: the reader has to know


def test_the_old_legs_say_which_names_were_used(lower, mech):
    """Only a file with rods takes anything from names, and then the report tells."""
    told = checks.untested(lower, mech) + load.assign(lower, mech).notes
    for words in ("servo_knee with thigh", "knee turns knee_upper by 0.5, knee_lower by 0.5 because of its name", "waist_servo: taken as the servos"):
        assert sum(words in t for t in told) == 1, words
    with pytest.raises(ValueError, match="knee, but kinematics.json has no such joint"):
        Mechanism({k: v for k, v in mech.kin.items() if k not in ("rods", "sliders")})


@pytest.mark.parametrize("level", ["quick", "full"])
def test_left_and_right_of_one_joint_are_bent_together(tmp_path, level):
    """Both arms leaned inward by 35: the hands meet in the middle, but only while the other joint is straight. One arm alone meets nothing, and that they were never leaned together stood nowhere."""
    m = build(tmp_path / "m", dict(base=("base", 1, box((-24, -4, -10), (24, 4, -5)), "resin"), arm=("arm", 2, box((-32, -2, 0), (-28, 2, 29)), "resin"), hand=("hand", 2, box((-32, -2, 35), (-28, 2, 60)), "resin")),
              dict(lean=J("base", "arm", (-30, 0, 0), Y), twist=J("arm", "hand", (-30, 0, 32), X)), dict(lean=(-5, 35), twist=(0, 90)))
    assert met(report(m, tmp_path, level)["motion"]["contacts"]) == {frozenset(("hand", "R_hand"))}


def test_one_joint_on_both_sides_is_not_said_to_be_moved_alone(tmp_path):
    arm = dict(base=("base", 1, box((-24, -4, -10), (24, 4, -5)), "resin"), arm=("arm", 2, box((-32, -2, 0), (-28, 2, 29)), "resin"))
    said_ = report(build(tmp_path / "m", arm, dict(lean=J("base", "arm", (-30, 0, 0), Y)), dict(lean=(-5, 35))), tmp_path)["not_tested"]
    assert "motion: lean: left and right were bent together only to the same angle and to opposite ends of the range" in said_ and not any(t.startswith("motion: ") and "one at a time" in t for t in said_)


def test_what_was_never_bent_together_is_named():
    """Three joints with names of their own: whether two of them are ever bent at the same time follows from the poses, not from a list of known names."""
    names = ("one", "two", "three")
    mech = Mechanism(dict(joints={n: J("base" if i == 0 else f"b{i - 1}", f"b{i}", (0, 0, 10 * i), X) for i, n in enumerate(names)}, limits_deg={n: dict(range=[-20, 20]) for n in names}))
    use = checks.poses(mech, "quick")[0]
    assert checks.apart(mech, use) == {} and checks.unmet(mech, use) == {} and set(checks.loners(mech)) == set(names)
    alone = [{n: 20} for n in names]
    assert checks.apart(mech, alone) == {"one": ["three", "two"], "three": ["two"]} and checks.unmet(mech, alone) == {n: [-20, 20] for n in names}
    assert checks.apart(mech, [*alone, {"one": 20, "two": 20}]) == {"one": ["three"], "three": ["two"]}


def test_a_rule_that_forbids_every_common_pose_is_told(tmp_path):
    m = build(tmp_path / "m", {n: (b, 1, box((40 * i, 0, 0), (40 * i + 5, 5, 5)), "resin") for i, (n, b) in enumerate((("a", "base"), ("b", "low"), ("c", "top")))},
              dict(low=J("base", "low", (0, 0, 0), X), top=J("low", "top", (0, 0, 10), X)), dict(low=(0, 20), top=(0, 20)), sides=False, avoid=[dict(pose=dict(low=[1, 20], top=[1, 20]), why="planted")])
    r = report(m, tmp_path)
    assert said(r, "bent together with no other joint", "low at 20", "top at 20") and not said(r, "low", "bent together with one other joint at a time")


def test_catch_of_a_joint_that_an_angle_of_another_name_turns():
    """'open' turns the lid by 0.5: the hook is through after twice the angle. Its overlap was a contact like any other."""
    kin = dict(joints=dict(lid=J("base", "lid", (0, 0, 0), X, catch=dict(parts=["a", "b"], until_deg=5, bend_mm=.5, strain_percent=1))), limits_deg=dict(open=dict(range=[0, 80], drives=dict(lid=.5))))
    assert checks.catches(Mechanism(kin)) == [dict(joint="open", parts=["a", "b"], until=10.0, strain=1, bend=.5)]


# ------------------------------------------------------------------ what is moved along, or stands there
CHEST, FLANGE = box((-20, -5, 5), (20, 5, 12)) + box((-3, -3, .1), (3, 3, 5)), box((-5, -5, -5), (5, 5, 0))
SHOULDER = box((-26, -8, 2), (-16, 8, 16)) - box((-20.2, -5.2, 4.8), (-10, 5.2, 12.2))          # pushed on from the side: nothing can come down past it
UP = dict(up=J("base", "chest", (0, 0, 0), Z)), dict(up=(-1, 1))


def body_of_chest(tmp_path, steps, chest=CHEST, shoulder=SHOULDER, flange=FLANGE, **more):
    return build(tmp_path / "m", dict(flange=("base", 1, flange, "resin"), chest=("chest", 1, chest, "resin"), shoulder=("chest", 2, shoulder, "resin")), *UP, steps, **more)


def out(name, parts, way, **more):
    return dict(step=name, parts=parts, way_out_world=list(way), **more)


LEFT_ON, DOWN = out("left shoulder from the side", ["shoulder"], (-1, 0, 0)), out("chest and shoulder down", ["chest", "shoulder"], Z)


@pytest.mark.parametrize("against", [None, ["flange", "R_shoulder"]])
def test_a_right_copy_mounted_before_is_in_the_way(tmp_path, against):
    """R_shoulder stands there by an earlier step of its own. It was moved along with the chest, and the 152 mm3 between them were in no report."""
    m = body_of_chest(tmp_path, [out("right shoulder on the bench frame", ["R_shoulder"], X), DOWN | ({"against": against} if against else {})])
    by_hand = max((CHEST.translate((0, 0, h)) ^ SHOULDER.mirror(X)).volume() for h in np.arange(0, 20, .4))
    r, row = report(m, tmp_path), order.replay_step(m, 1)
    assert set(row["between"]) == {"chest", "R_shoulder"} and row["worst_mm3"] == pytest.approx(by_hand, rel=.02) and not r["ok"] and said(r, "snag of", "R_shoulder")
    assert said(r, "R_shoulder is mounted by a step of its own, so it does not go along with shoulder")


def test_a_right_copy_that_comes_later_is_no_obstacle(tmp_path):
    m = body_of_chest(tmp_path, [LEFT_ON, DOWN, out("right shoulder from the side", ["R_shoulder"], X)])
    assert [order.replay_step(m, i)["ok"] for i in range(3)] == [True, True, True]


def test_a_left_step_is_tried_on_the_right_where_the_middle_is_not_alike(tmp_path):
    """The step names only the left peg; the wall that stands in the way of the right one was never met."""
    r = order.replay_step(pair(tmp_path, [step("pegs", ["peg"], (0, 0, -60))], wall=(-21, -19)), 0)
    assert r["ok"] is False and set(r["between"]) == {"R_peg", "wall"}


def test_the_way_over_the_middle_meets_the_right_copies(tmp_path):
    """A module of parts that all have a right copy: the left block goes out through the right one. Only a part in the middle, wherever it was, made the right ones obstacles."""
    parts = dict(post=("base", 2, box((-20, -5, -5), (-10, 5, 5)), "resin"), block=("base", 2, box((-20, -5, 6), (-10, 5, 16)), "resin"))
    m = build(tmp_path / "m", parts, {}, {}, [out("post", ["post"], Z), out("block over the middle", ["block"], X)])
    r = order.replay_step(m, 1)
    assert r["ok"] is False and set(r["between"]) == {"block", "R_block"}


def test_a_name_in_against_means_the_right_copy_too(tmp_path):
    """'against' lists what stands there by its left names: for a part in the middle the right copy stands there as well."""
    s = [out("shoulders", ["shoulder"], (-1, 0, 0), against=["chest"]), out("plug from the right", ["plug"], X, against=["chest", "shoulder"])]
    m = build(tmp_path / "m", dict(chest=("chest", 1, CHEST, "resin"), shoulder=("chest", 2, SHOULDER, "resin"), plug=("chest", 1, box((10, -2, 13), (15, 2, 15)), "resin")), *UP, s)
    r = order.replay_step(m, 1)
    assert r["ok"] is False and set(r["between"]) == {"plug", "R_shoulder"}


NOSE = box((-26, -5, -12), (-20.2, 5, 12)) + box((-20.3, -5, -12), (-19.5, 5, -10))              # a nose under the lower edge of the flange
HOOK = dict(part="shoulder", bend_mm=.8, strain_percent=1.0)


@pytest.mark.parametrize("more", [dict(snap=[HOOK]), dict(snap=[HOOK], against=["flange"]), dict(snap=[HOOK | dict(overlap_between=[["shoulder", "flange"]])])], ids=["hook", "with against", "with the pair"])
def test_a_hook_named_on_the_left_is_the_same_hook_on_the_right(tmp_path, more):
    """The right copy goes along with the chest and its nose snaps past the flange like the left one. It was a problem that nobody could get rid of."""
    m = body_of_chest(tmp_path, [LEFT_ON, DOWN | more], chest=box((-20, -5, 5), (20, 5, 12)), shoulder=NOSE, flange=box((-20, -5, -9.5), (20, 5, 0)))
    r = order.replay_step(m, 1)
    assert r["ok"] is True and r["hook_mm3"] > 1, r
    del m.order["order"][1]["snap"]
    assert order.replay_step(m, 1)["ok"] is False            # and without the hook it is a collision


def test_what_is_said_of_the_right_copy_itself_goes_before(tmp_path):
    m = body_of_chest(tmp_path, [LEFT_ON, DOWN])
    own = dict(part="R_shoulder", bend_mm=.1)
    both = order._both(dict(step="x", parts=["chest", "shoulder"], press_fit=[["shoulder", "flange"]], snap=[HOOK, own]), m.parts)
    assert both["press_fit"] == [["shoulder", "flange"], ["R_shoulder", "flange"]] and both["snap"] == [HOOK, own]


def test_parts_left_off_are_named_even_without_steps(tmp_path):
    """An overlap at rest was no problem because parts_not_placed names the part, and without build steps no line said so."""
    parts = dict(box=("base", 1, box((0, 0, 0), (20, 20, 20)), "resin"), block=("base", 2, box((-15, 5, 5), (5, 15, 15)), "resin"))
    r = report(build(tmp_path / "m", parts, {}, {}, [], order=dict(parts_not_placed=["block"])), tmp_path)
    assert said(r, "overlap at rest: ", "block", "does not count, parts_not_placed leaves one of them off") and said(r, "parts_not_placed leaves off block")


def test_a_bent_joint_is_bent_on_the_side_that_is_moved(tmp_path):
    """The step of a right part is done with the right joint bent; the file writes the joint without a side."""
    parts = dict(base=("base", 1, box((-5, -5, -5), (5, 5, 5)), "resin"), arm=("arm", 2, box((-40, -2, -2), (-10, 2, 2)), "resin"))
    s = [out("right arm", ["R_arm"], X, pose_deg=dict(lift=30)), out("left arm", ["arm"], (-1, 0, 0), pose_deg=dict(lift=30))]
    m = build(tmp_path / "m", parts, dict(lift=J("base", "arm", (-10, 0, 0), Y)), dict(lift=(0, 90)), s)
    R, L = (order._posed(m, x) for x in s)
    assert not np.allclose(R["R_arm"], np.eye(4)) and np.allclose(R["arm"], np.eye(4)) and np.allclose(L["R_arm"], np.eye(4)) and not np.allclose(L["arm"], np.eye(4))


# ------------------------------------------------------------------ one servo, all it holds, and every servo that is not calculated
WEIGHT = box((80, -15, -15), (100, 15, 15))
MM = 20 * 30 * 30 * load.STEEL * 1e-4                        # kg cm of the weight per mm of lever


def servo(i, copies=1, what=SERVO, body="base"):
    return body, copies, box((-60 - 20 * i, -5, -5), (-50 - 20 * i, 5, 5)), what


def chain(root, limits, parts=None, **joints):
    """Hinges a, b, c at x = 0, 30, 60 and a steel weight at x = 90 on the last one; joints: further keys of each"""
    link = lambda b, x: (b, 1, box((x + 5, -.05, -.05), (x + 20, .05, .05)), "resin")
    P = dict(base=("base", 1, box((-16, -4, -4), (-11, 4, 4)), "resin"), s0=servo(0), la=link("ba", 0), lb=link("bb", 30), weight=("bc", 1, WEIGHT, "steel")) | (parts or {})
    return build(root, P, {n: J(p, c, (x, 0, 0), Y, **joints.get(n, {})) for n, p, c, x in (("a", "base", "ba", 0), ("b", "ba", "bb", 30), ("c", "bb", "bc", 60))}, limits, sides=False)


def loads(m, tmp_path, level="full"):
    with Engine(m, 1, store=tmp_path / "store") as e:
        return checks.torques(e, level)


SMALL = dict(a=(-5, 5), b=(-5, 5), c=(-5, 5))
CURL = dict(curl=dict(range=[-9, 9], drives=dict(a=1 / 3, b=1 / 3, c=1 / 3)))


def test_one_servo_named_by_every_joint_it_drives_holds_them_all(tmp_path):
    """Named by three hinges it was three servos, each with its own part of the load, and none of them was too weak."""
    by = dict(servo="s0")
    t = loads(chain(tmp_path / "three", CURL, a=by, b=by, c=by), tmp_path)
    once = loads(chain(tmp_path / "once", CURL, a=by), tmp_path)
    assert list(t["servos"]) == ["a + b + c"] and t["servos"]["a + b + c"]["servo_kgcm"] == pytest.approx(MM * (90 + 60 + 30), rel=.02) == once["servos"]["a"]["servo_kgcm"]
    assert t["problems"] and once["problems"]                # 2.5 of 1.5; the most loaded hinge alone 1.3


def test_joints_that_one_servo_cannot_turn_together_are_added_and_named(tmp_path):
    """Two angles that move freely of each other, one servo: nobody can build that, but the load must not be made smaller by it."""
    t = loads(chain(tmp_path / "m", SMALL, a=dict(servo="s0"), c=dict(servo="s0")), tmp_path)
    assert t["servos"]["a + c"]["servo_kgcm"] == pytest.approx(MM * (90 + 30), rel=.02) and [x for x in t["not_tested"] if "servo s0 is named by a + c, which one servo cannot turn" in x]


@pytest.mark.parametrize("copies", [1, 2])
def test_a_servo_that_is_there_once_holds_both_sides(tmp_path, copies):
    """One servo for the left and the right arm was two rows, each with one arm."""
    parts = dict(base=("base", 1, box((-5, -5, -5), (5, 5, 5)), "resin"), s0=servo(0, copies), arm=("arm", 2, box((-40, -15, -15), (-20, 15, 15)), "steel"))
    m = build(tmp_path / "m", parts, dict(lift=J("base", "arm", (-10, 0, 0), Y, servo="s0")), dict(lift=(-20, 20)))
    t, one = loads(m, tmp_path)["servos"], MM * 20
    assert {n: r["servo_kgcm"] for n, r in t.items()} == ({"lift (L+R)": pytest.approx(2 * one, rel=.02)} if copies == 1 else {"L.lift": pytest.approx(one, rel=.02), "R.lift": pytest.approx(one, rel=.02)})


def test_no_pose_by_chance_loads_a_shared_servo_more(tmp_path):
    drives = dict(curl=dict(range=[-60, 60], drives=dict(a=.5, b=.5)), c=(-80, 80))
    m = chain(tmp_path / "m", drives, a=dict(servo="s0", ratio=2), b=dict(servo="s0", ratio=2), c=dict(servo="s1"), parts=dict(s1=servo(1, body="bb")))
    mech, rng, got = Mechanism(m.kin), np.random.default_rng(5), loads(m, tmp_path)["servos"]
    W, most = load.bodies(m), {}
    for _ in range(400):
        for s, t in load.torques(m, mech, {j: float(rng.uniform(*r)) for j, r in mech.joints.items()}, W).items():
            most[s] = max(most.get(s, 0), t["servo_kgcm"])
    assert set(got) == {"a + b", "c"} and all(0 < v <= got[s]["servo_kgcm"] * 1.02 + .001 for s, v in most.items())


@pytest.mark.parametrize("limits,joints,parts,text", [
    (SMALL, dict(a=dict(servo="s0"), c=dict(servo="s1")), dict(s0=servo(0, what="bought: steel gear servo DS3218"), s1=servo(1)), "the text of s0 names no servo that is known, so its load is not calculated"),
    (dict(c=(-5, 5)), dict(a=dict(servo="s0")), {}, "joint a names the servo s0, but no angle of limits_deg turns it, so its load is not calculated"),
    (SMALL, dict(a=dict(servo="s0")), {}, "no servo is named for b, c; what holds them is not calculated"),
    (SMALL, dict(a=dict(servo="s0")), dict(s0=servo(0, 2)), "servo s0 is there twice, but joint a once: one of the two is taken to hold all of it"),
    (SMALL, dict(a=dict(servo="s0")), dict(rack=("bc", 1, box((120, 0, 0), (130, 9, 9)), dict(what="resin", module="stand"))), "rack: 'module' says stand, so they were not weighed")],
    ids=["unknown text", "no angle", "no servo", "two for one joint", "stand"])
def test_what_the_load_leaves_out_is_named(tmp_path, limits, joints, parts, text):
    assert [x for x in loads(chain(tmp_path / "m", limits, parts, **joints), tmp_path)["not_tested"] if text in x]


def test_a_servo_of_a_rod_may_be_named_and_can_do_nothing_else(lower, mech):
    k = copy.deepcopy(mech.kin)
    shaft = load.SHAFTS["knee"][0]
    k["joints"][shaft]["servo"] = "pitch_servo"              # the one that also turns the hip
    who = load.assign(lower, Mechanism(k))
    assert who.rows["L.knee"]["part"] == "pitch_servo" and [t for t in who.wrong if "servo pitch_servo is named by rod" in t and "one servo cannot turn both" in t]
    k["joints"][shaft]["servo"] = "gone"
    who = load.assign(lower, Mechanism(k))
    assert "L.knee" not in who.rows and [t for t in who.notes if "names the servo gone, which is not in manifest.json" in t]


# ------------------------------------------------------------------ names with a dot, keys that are missing
def test_a_joint_name_may_have_a_dot(tmp_path):
    at = turned((20, 0, 0), (0, 0, 0), Y, 45)
    parts = dict(base=("base", 1, box((-5, -5, -20), (5, 5, -5)), "resin"), s0=servo(0), lever=("arm", 1, box((5, -1, -1), (30, 1, 1)), "resin"), post=("base", 1, around(at, 2), "resin"))
    m = build(tmp_path / "m", parts, {"neck.yaw": J("base", "arm", (0, 0, 0), Y, servo="s0")}, {"neck.yaw": (0, 90)}, sides=False)
    r = report(m, tmp_path, "full")
    assert frozenset(("lever", "post")) in met(r["motion"]["contacts"]) and set(r["load"]["servos"]) == {"neck.yaw"}
    assert vi.joint("neck.yaw") == "neck.yaw" and vi.joint("R.neck.yaw") == "neck.yaw phải" and vi.joint("L.knee") == "gối trái"


def test_the_page_opens_a_module_with_a_dot_in_a_name(tmp_path, serve):
    """/api/model looked up 'yaw'. A knee that counts downward is bent by the buttons too."""
    parts = dict(base=("base", 1, box((-5, -5, -20), (5, 5, -5)), "resin"), lever=("arm", 1, box((5, -1, -1), (30, 1, 1)), "resin"))
    limits = {"neck.yaw": dict(range=[0, 90], plus="to the left"), "L.knee": [-90, 0], "R.knee": [-90, 0], "L.hip_roll": [0, 20], "R.hip_roll": [0, 20]}
    m = build(tmp_path / "m", parts, {n: J("base", "arm" if n == "neck.yaw" else f"b{i}", (0, 0, 0), Y) for i, n in enumerate(limits)}, limits, sides=False)
    got = serve(m.root).get("/api/model")
    assert got["joints"]["neck.yaw"]["plus"] == "to the left" and [p["q"] for p in got["presets"] if p["label"] == "Gập gối"] == [{"L.knee": -90, "R.knee": -90}]


def test_a_name_that_looks_like_a_side_is_refused():
    kin = dict(sides=dict(middle=[]), joints={"L.lift": J("base", "arm", (0, 0, 0), Y)}, limits_deg={"L.lift": dict(range=[0, 10])})
    with pytest.raises(ValueError, match="L.lift"):
        Mechanism(kin)


def places(d, at=()):
    """The way to every key and to the first entries of every list"""
    for k, v in d.items() if isinstance(d, dict) else enumerate(d[:2]) if isinstance(d, list) else ():
        yield (*at, k)
        yield from places(v, (*at, k))


def changed(d, at, new):
    d = x = copy.deepcopy(d)
    for k in at[:-1]:
        x = x[k]
    if new is KeyError:
        del x[at[-1]]
    else:
        x[at[-1]] = new
    return d


@pytest.mark.parametrize("new", [KeyError, None, "x", -1.5, [], {}, math.nan], ids=["missing", "null", "text", "number", "list", "object", "nan"])
def test_any_wrong_key_of_the_kinematics_is_told_in_a_sentence(lower, mech, new):
    """rods/knee_link without on_horn was KeyError: 'on_horn'. Every key of the largest file and of the ones the legs do not use, one at a time."""
    arm = dict(joints=dict(roll=J("chest", "arm", (-5, 0, 20), Y, once=False, ratio=2, servo="s", catch=dict(parts=["a", "b"], until_deg=5, bend_mm=1, strain_percent=2)), bow=J("base", "chest", (0, 0, 0), X)),
               limits_deg=dict(roll=dict(range=[0, 60], sign=-1), lean=dict(range=[-20, 20], drives=dict(bow=.5))), sides=dict(middle=["a"]), bodies=dict(base=dict(parts=["a"]), arm=dict(parts=["b"])), carried=dict(plate="arm"),
               least_angle=[dict(joint="roll", against="lean", at=[0, 20], least=[0, 10], why="x")], avoid=[dict(pose=dict(roll=[20, 60], lean=[10, 20]), why="y")])
    for kin in ({k: mech.kin[k] for k in ("joints", "rods", "sliders", "limits_deg", "frames", "sides", "both_knees_alike", "bodies")}, arm):
        for at in places(kin):
            k = changed(kin, at, new)
            try:
                m, q = Mechanism(k), {}
                m.pose({j: r[1] / 2 for j, r in m.joints.items()})
                q = {j: r[1] for j, r in m.joints.items()}
                checks.forbidden(k, q), checks.lifted(m, q), checks.catches(m), load.assign(lower, m)
            except (ValueError, NoSolution) as e:
                assert len(str(e)) > 15, (at, e)
            except Exception as e:
                pytest.fail(f"{'/'.join(map(str, at))} = {new!r}: {type(e).__name__}: {e}")


@pytest.mark.parametrize("deg, named", [(90, False), (170, True), (-1, True)])
def test_a_step_done_beyond_the_range_of_a_joint_is_named(tmp_path, deg, named):
    """The way out of a step was tried with the lid opened farther than it can be opened, and no line said so."""
    parts = dict(base=("base", 1, box((-6, -6, -30), (6, 6, -20)), "resin"), lid=("lid", 1, box((5, -1, -1), (30, 1, 1)), "resin"))
    r = report(build(tmp_path / "m", parts, dict(lid=J("base", "lid", (0, 0, 0), Z)), dict(lid=(0, 90)), [out("lid on", ["lid"], Z, pose_deg=dict(lid=deg))], sides=False), tmp_path)
    assert (f"order: step 1 'lid on': pose_deg bends lid to {deg}, but its range is 0 to 90" in r["not_tested"]) == named


def test_what_is_not_left_off_is_not_said_to_be(tmp_path):
    """parts_not_placed with the name of a right copy leaves nothing off, so the report may not say that the overlaps of it do not count."""
    parts = dict(base=("base", 1, box((-9, 0, 0), (9, 9, 9)), "resin"), block=("base", 2, box((-20, 0, 0), (-8, 9, 9)), "resin"))
    r = report(build(tmp_path / "m", parts, {}, {}, [], order=dict(parts_not_placed=["R_block"])), tmp_path)
    assert "order: parts_not_placed names R_block, which is not in manifest.json" in r["problems"] and any(p.startswith("overlap at rest, not on record: ") and "R_block" in p for p in r["problems"])
    assert not any("leaves off" in t for t in r["not_tested"])


def test_a_key_that_is_there_twice_is_refused(tmp_path):
    """json keeps the last of two and says nothing: here the lid opened by 5 degrees or by 90."""
    m = build(tmp_path / "m", dict(a=("base", 1, box((0, 0, 0), (5, 5, 5)), "resin")), dict(lid=J("base", "lid", (0, 0, 0), X)), dict(lid=(0, 90)), sides=False)
    f = m.root / "kinematics.json"
    f.write_text(f.read_text(encoding="utf-8").replace('"limits_deg": {', '"limits_deg": {"lid": {"range": [0, 5]}, '), encoding="utf-8")
    with pytest.raises(ValueError, match="kinematics.json: the key lid is there twice"):
        Model.load(m.root, m.cache)


def test_a_step_that_moves_what_it_moves_against_is_a_problem(tmp_path):
    m = build(tmp_path / "m", dict(base=("base", 1, box((0, 0, 0), (9, 9, 9)), "resin"), a=("base", 1, box((0, 0, 9.1), (9, 9, 12)), "resin")), {}, {}, [out("a", ["a"], Z, against=["base", "a"])], sides=False)
    assert "order: step 1 'a': 'against' names a, which this step moves itself" in report(m, tmp_path)["problems"]


@pytest.mark.parametrize("key,value", [("joints", []), ("rods", ""), ("sliders", 0), ("bodies", False), ("limits_deg", []), ("carried", []), ("both_knees_alike", []), ("sides", []), ("sides", "")])
def test_only_null_is_the_same_as_no_key(key, value):
    """An empty value of another kind passed for a missing key: {"joints": []} was opened as a module that does not move."""
    kin = dict(joints=dict(lid=J("base", "lid", (0, 0, 0), X)), bodies=dict(base={}, lid={}), limits_deg=dict(lid=dict(range=[0, 5])))
    assert not faults(kin) and not faults(dict(kin, rods=None, carried=None, both_knees_alike=None))
    assert any(key in t for t in faults({**kin, key: value}))


@pytest.mark.parametrize("copies,read", [(4, True), ("2", True), (0, False), (2.5, False), (True, False), (None, False)])
def test_more_than_two_copies_are_read_and_named(tmp_path, copies, read):
    """A part that the module needs four times is a valid file, but only one of the four was tested and no line said so."""
    load_ = lambda: build(tmp_path / "m", dict(peg=("base", copies, box((0, 0, 0), (5, 5, 5)), "resin")), {}, {}, sides=False)
    if not read:
        with pytest.raises(ValueError, match="part peg: copies cannot be read"):
            load_()
        return
    assert ("part peg: copies is 4, only one of them is tested, the one at the place of the file" in report(load_(), tmp_path)["not_tested"]) == (copies == 4)


def test_the_command_line_says_which_key_is_missing(tmp_path):
    m = build(tmp_path / "m", dict(a=("base", 1, box((0, 0, 0), (5, 5, 5)), "resin")), dict(lid=J("base", "lid", (0, 0, 0), X)), dict(lid=(0, 5)), sides=False)
    f = m.root / "kinematics.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    del d["joints"]["lid"]["axis"]
    f.write_text(json.dumps(d), encoding="utf-8")
    r = subprocess.run([sys.executable, "-B", str(HERE.parent / "wb.py"), "check", str(m.root), "--jobs", "1"], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 2 and "joint lid has no axis" in r.stderr and "Traceback" not in r.stderr
    assert vi.fault(KeyError("axis")) == "thiếu mục 'axis' trong một file của cụm" and runpy.run_path(str(HERE.parent / "wb.py"))["reason"](KeyError("axis")) == "the key 'axis' is missing in a file of the module"


EMPTY = [("against", ""), ("against", False), ("press_fit", {}), ("snap", 0), ("pose_deg", []), ("worst_overlap_mm3", ""), ("ok", 0)]      # an empty value of another kind passed for a missing key


@pytest.mark.parametrize("change,key", [*(({k: v}, k) for k, v in EMPTY), (dict(ok=False), "worst_overlap_mm3"), (dict(press_fit=[["a"]]), "press_fit"), (dict(snap=[dict(part="a", bend_mm=-1)]), "snap"), (dict(snap=[dict(part="a", strain_percent=-3)]), "snap")],
                         ids=[*(f"{k} {v!r}" for k, v in EMPTY), "a snag without its size", "one part alone", "a hook that bends backward", "strain below nothing"])
def test_a_step_that_cannot_be_read_is_named(tmp_path, change, key):
    """ok: false without a size was KeyError in the escape search, and a strain of -3 % is below every limit."""
    m = build(tmp_path / "m", dict(base=("base", 1, box((0, 0, 0), (9, 9, 9)), "resin"), a=("base", 1, box((0, 0, 9.1), (9, 9, 12)), dict(what="resin", kind="shell"))), {}, {}, [out("a from above", ["a"], Z) | change], sides=False)
    r = report(m, tmp_path)
    assert said(r, f"order: step 1 'a from above': {key} is missing or cannot be read") and not r["ok"]
