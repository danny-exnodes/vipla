import json
import sys

import numpy as np
import pytest
from conftest import RD
from wb import kin
from wb.kin import Mechanism, NoSolution

S = np.diag([-1, 1, 1, 1])


def test_every_body_has_a_matrix(lower, mech):
    T = mech.pose({"L.knee": 30, "R.hip_pitch": 20})
    assert {lower.body_of(n) for n in lower.solids} <= set(T)


def test_joints(mech):
    each = {"hip_pitch": (-10, 45), "hip_roll": (-5, 20), "knee": (-3, 90), "ankle_pitch": (-18, 18), "ankle_roll": (-9, 9)}
    assert mech.joints == {**{f"{s}.{j}": r for s in "LR" for j, r in each.items()}, "waist_yaw": (-30, 30)}


def test_zero_pose_is_identity(mech):
    assert all(np.allclose(T, np.eye(4), atol=1e-9) for T in mech.pose({}).values())


@pytest.mark.parametrize("knee,pitch,roll", [(45, 0, 0), (90, 10, 5), (-3, -18, 0)])
def test_leg_matches_old_simulator(mech, old_sim, knee, pitch, roll):
    new = mech.pose({"L.knee": knee, "L.ankle_pitch": pitch, "L.ankle_roll": roll})
    for body, T in old_sim.pose(knee=knee, ankle_pitch=pitch, ankle_roll=roll)[0].items():
        assert np.abs(new[body] - T).max() < 1e-3


def test_right_leg_is_mirror(mech):
    T = mech.pose({"L.knee": 60, "R.knee": 60})
    assert np.allclose(T["R_shin"], S @ T["shin"] @ S, atol=1e-9)
    T = mech.pose({"R.knee": 60, "R.hip_pitch": 30, "R.hip_roll": 10})                    # the left leg stays
    assert np.allclose(T["shin"], np.eye(4), atol=1e-9) and T["R_foot"][0, 3] != 0


def test_signs(mech, lower):
    """Plus as in limits_deg, seen on the centre of the foot (y = front, left foot at x < 0)."""
    box = np.array(lower.solids["foot_core"].bounding_box())
    c = np.r_[(box[:3] + box[3:]) / 2, 1]
    move = lambda j: mech.pose({j: 10})["foot"] @ c - c
    assert move("L.hip_pitch")[1] > 5 and move("L.hip_roll")[0] < -5 and move("L.knee")[1] < -5
    toe = np.r_[(box[0] + box[3]) / 2, box[4], box[2], 1]
    assert (mech.pose({"L.ankle_pitch": 10})["foot"] @ toe - toe)[2] > 1


def test_impossible_pose(mech):
    with pytest.raises(NoSolution):
        mech.pose({"L.ankle_pitch": 89})
    q, why = mech.clamp({"L.knee": 200})
    assert q["L.knee"] == 90 and "L.knee" in why


def test_clamp_stops_at_the_last_solvable_angle(lower):
    """Limits wider than the linkage can follow: no crash, no NaN, and the reason is given."""
    kin = {**lower.kin, "limits_deg": {**lower.kin["limits_deg"], "knee": {"range": [-3, 170]}}}
    m = Mechanism(kin)
    q, why = m.clamp({"L.knee": 170, "R.knee": 40})
    assert q["L.knee"] == pytest.approx(126.1, abs=0.3) and q["R.knee"] == 40 and set(why) == {"L.knee"}   # 126.1: note of knee_drive
    assert all(np.isfinite(T).all() for T in m.pose(q).values())
    with pytest.raises(NoSolution):
        m.pose({"L.knee": q["L.knee"] + 0.1})


def test_whole_range_is_solvable(mech):
    for c in np.ndindex(2, 2, 2, 2, 2):
        q = {j: r[i] for i, (j, r) in zip(c, mech.joints.items())}
        assert mech.clamp(q) == (q, {}) and all(np.isfinite(T).all() for T in mech.pose(q).values())


def test_bad_input(mech):
    with pytest.raises(ValueError):
        mech.pose({"L.elbow": 1})
    with pytest.raises(ValueError):
        mech.pose({"L.knee": float("nan")})
    q, why = mech.clamp({"L.knee": float("nan")})
    assert q["L.knee"] == 0 and "L.knee" in why


def test_servo_angles_match_table(mech, lower):
    t = lower.kin["servo_table"]
    for joint, shaft, rows in (("hip_pitch", "pitch_servo_shaft", t["pitch_forward_to_servo"]), ("hip_roll", "roll_servo_shaft", t["roll_outward_to_servo"])):
        for v, servo in rows:
            assert abs(mech.solve({"L." + joint: v})[1]["L"][shaft]["angle"]) == pytest.approx(abs(servo), abs=0.05)


def test_simple_hinge():
    """A new module needs only joints, bodies and limits: no rods, one side."""
    m = Mechanism(dict(joints={"lid": dict(parent="box", child="lid", point=[0, 0, 10], axis=[1, 0, 0])}, bodies={"box": {}, "lid": {}}, limits_deg={"lid": {"range": [0, 90]}}))
    T = m.pose({"lid": 90})
    assert m.joints == {"lid": (0, 90)} and np.allclose(T["box"], np.eye(4)) and np.allclose(T["lid"] @ [0, 1, 10, 1], [0, 0, 11, 1])


@pytest.fixture(scope="module")
def old_hip():
    sys.path.insert(0, str(RD / "hip-pelvis/build"))
    import interface_check
    interface_check.setup()
    return interface_check


@pytest.mark.parametrize("pitch,roll", [(45, 20), (-10, -5)])
def test_hip_matches_old_check(lower, mech, old_hip, pitch, roll):
    from trimesh.triangles import closest_point
    T = mech.pose({"L.hip_pitch": pitch, "L.hip_roll": roll})
    pelvis, yoke, flange = old_hip.hip(pitch, roll)
    old = {**pelvis, **yoke, **flange}
    for name in ("pitch_link", "roll_link", "pitch_horn", "roll_horn", "pitch_crank_pin", "roll_crank_pin", "hip_flange", "hip_yoke"):
        V, _ = arrays(lower.solids[name].transform(T[lower.body_of(name)][:3]))
        W, F = arrays(old[name])
        if len(V) == len(W) and np.abs(V - W).max() < 0.01:
            continue                                         # same mesh, moved the same way
        far = max(min(np.linalg.norm(closest_point(W[F], np.repeat(p[None], len(F), 0)) - p, axis=1)) for p in V)
        assert far < 0.01, name
    assert np.abs(T["thigh"] - old_hip.Mr(roll) @ old_hip.Mp(pitch)).max() < 1e-3


def arrays(solid):
    m = solid.to_mesh()
    return np.asarray(m.vert_properties, float)[:, :3], np.asarray(m.tri_verts)


def test_clamp_does_not_jump_over_a_gap(lower):
    """Ankle pitch has solutions again far beyond the angles where it has none: the slider must stop before the gap."""
    kin = {**lower.kin, "limits_deg": {**lower.kin["limits_deg"], "ankle_pitch": {"range": [-180, 180]}}}
    m = Mechanism(kin)
    m.pose({"L.ankle_pitch": 170})                           # solvable, but not reachable
    for v in (170, -170):
        for side in "LR":
            q, why = m.clamp({side + ".ankle_pitch": v})
            assert 18 < abs(q[side + ".ankle_pitch"]) < 89 and set(why) == {side + ".ankle_pitch"}


def test_chain_of_plain_hinges():
    """Shoulder and elbow of a new module, elbow listed first: the forearm follows both, parts nobody moves stay, either turning direction works."""
    joints = {"elbow": dict(parent="upper", child="fore", point=[10, 0, 0], axis=[0, 0, 2]), "shoulder": dict(parent="torso", child="upper", point=[0, 0, 0], axis=[0, 0, 1])}
    kin = dict(joints=joints, bodies={"torso": {}, "upper": {}, "fore": {}, "sign": {}}, limits_deg={"shoulder": {"range": [-90, 90]}, "elbow": {"range": [-120, 0]}})
    m = Mechanism(kin)
    T = m.pose({"shoulder": 90, "elbow": -90})
    assert np.allclose(T["upper"] @ [10, 0, 0, 1], [0, 10, 0, 1]) and np.allclose(T["fore"] @ [20, 0, 0, 1], [10, 10, 0, 1])
    assert np.allclose(T["torso"], np.eye(4)) and np.allclose(T["sign"], np.eye(4))
    assert m.clamp({"elbow": 30})[0] == {"elbow": 0} and m.clamp({"shoulder": 45}) == ({"shoulder": 45}, {})
    assert set(Mechanism(kin | dict(sides="both")).joints) == {"shoulder", "L.elbow", "R.elbow"}      # a joint in the middle exists once, unless the file says otherwise
    kin["joints"]["shoulder"]["once"] = False
    two = Mechanism(kin | dict(sides="both"))                # with sides the right arm is the mirror image
    T = two.pose({"L.elbow": -90, "R.elbow": -90})
    assert np.allclose(T["R_fore"], S @ T["fore"] @ S) and set(two.joints) == {"L.shoulder", "L.elbow", "R.shoulder", "R.elbow"}


def test_demo_module_opens(tmp_path):
    from demo.build import DEFAULTS, build
    from wb.model import Model
    build(DEFAULTS, tmp_path)
    m = Model.load(tmp_path, tmp_path / "cache")
    k = Mechanism(m.kin)
    T = k.pose({"lid": 90})
    top = np.array(m.solids["lid"].transform(T[m.body_of("lid")][:3]).bounding_box())
    assert k.joints == {"lid": (0, 90)} and top[5] > 40 and np.allclose(T[m.body_of("hinge_pin")], np.eye(4))      # the lid stands upright, the pin stays


# ------------------------------------------------------------------ what hangs on a linkage, and files that contradict themselves
def leg(mech, **more):
    """kinematics.json of the lower body, changed"""
    k = json.loads(json.dumps(mech.kin))
    for n, v in more.items():
        k[n] = {**k.get(n, {}), **v}
    return k


@pytest.mark.parametrize("on", ["horn", "rod", "slider"])
def test_a_body_on_a_linkage_goes_along(mech, on):
    """It stood still when a horn, a rod or a cover carried it, so a part on it could hit nothing."""
    J, rods, sliders = mech.kin["joints"], mech.kin["rods"], mech.kin["sliders"]
    n, r = next(iter(rods.items()))
    by = dict(horn=J[kin.RODS[n][0]]["child"], rod=r["body"], slider=next(iter(sliders)))[on]
    fixed = kin.Mechanism(leg(mech, bodies={"flag": {"parts": []}}, carried={"flag": by}))
    hinged = kin.Mechanism(leg(mech, bodies={"flag": {"parts": []}}, joints={"wiggle": dict(parent=by, child="flag", point=[0, 0, 0], axis=[1, 0, 0])}))
    q = {"L.knee": 60.0, "L.hip_pitch": 20.0, "L.ankle_pitch": 5.0}
    for m in (fixed, hinged):
        T = m.pose(q)
        assert np.allclose(T["flag"], T[by]) and not np.allclose(T["flag"], np.eye(4), atol=.01)


def two(**more):
    J = dict(low=dict(parent="pelvis", child="mid", point=[0, 0, 0], axis=[1, 0, 0]), up=dict(parent="mid", child="top", point=[0, 0, 10], axis=[1, 0, 0]))
    return {**dict(joints=J, limits_deg={"low": {"range": [0, 40]}, "up": {"range": [-20, 20]}}), **more}


@pytest.mark.parametrize("change,text", [
    (dict(limits_deg={"low": {"range": [0, 40], "sign": -1, "drives": {"low": 1}}}), "both sign and drives"),
    (dict(limits_deg={"low": {"range": [40, 0]}}), "runs from high to low"), (dict(limits_deg={"low": [0, 40]}), "must be"), (dict(limits_deg={"low": {"range": [0, None]}}), "must be"),
    (dict(limits_deg={"low": {"range": [0, 40], "sign": 0.5}}), "1 or -1"), (dict(limits_deg={"low": {"range": [0, 40], "drives": {}}}), "drives must be"),
    (dict(limits_deg={"low": {"range": [0, 40], "drives": {"nobody": 1}}}), "no such joint"), (dict(carried={"lamp": "ceiling"}), "nowhere else"),
    (dict(joints={"low": dict(parent="pelvis", child="mid", point=[0, 0, 0], axis=[0, 0, 0])}), "no direction"), (dict(joints={"low": dict(parent="pelvis", child="mid", point=[0, 0], axis=[1, 0, 0])}), "three numbers"),
    (dict(joints={"low": dict(parent="pelvis", child="mid", point=[0, 0, 0], axis=[1, 0, 0], ratio=0)}, limits_deg={}), "other than 0")])
def test_a_file_that_contradicts_itself_is_refused(change, text):
    """Every one of these was read in some way and tested as another mechanism than the author meant."""
    kin.Mechanism(two())
    with pytest.raises(ValueError, match=text):
        kin.Mechanism(two(**change))


@pytest.mark.parametrize("name", ["hip_pitch", "ankle_pitch", "elbow"])
def test_the_name_of_a_joint_does_not_turn_it_round(name):
    """hip_pitch and ankle_pitch count backwards only in the legs with rods, which were built like that."""
    k = dict(joints={name: dict(parent="pelvis", child="arm", point=[0, 0, 0], axis=[0, 0, 1])}, limits_deg={name: {"range": [0, 90]}})
    assert np.allclose(kin.Mechanism(k).pose({name: 90})["arm"][:3, :3] @ [1, 0, 0], [0, 1, 0]) and not kin.backward(k)


def test_legs_with_rods_count_backwards_and_say_so(mech):
    assert kin.backward(mech.kin) == ["hip_pitch", "ankle_pitch"]
    said = leg(mech)
    said["limits_deg"]["hip_pitch"]["sign"] = -1
    assert kin.backward(said) == ["ankle_pitch"] and np.allclose(kin.Mechanism(said).pose({"L.hip_pitch": 20})["thigh"], mech.pose({"L.hip_pitch": 20})["thigh"])


def test_a_plain_joint_named_knee():
    """'knee' drives the two hinges of the double knee only where the file has no joint of that name."""
    k = dict(joints={"knee": dict(parent="pelvis", child="shin", point=[0, 0, 0], axis=[0, 0, 1])}, limits_deg={"knee": {"range": [0, 90]}})
    assert np.allclose(kin.Mechanism(k).pose({"knee": 90})["shin"][:3, :3] @ [1, 0, 0], [0, 1, 0])


def test_one_angle_for_two_joints_that_exist_once():
    """The angle has a name of its own. It was taken as left and right, and the left one alone moved nothing of the right arm."""
    k = two(sides={"middle": []}, limits_deg={"bend": {"range": [0, 60], "drives": {"low": .5, "up": .5}}})
    k["joints"]["arm"] = dict(parent="top", child="arm", point=[5, 0, 20], axis=[1, 0, 0])
    for n in ("low", "up"):
        k["joints"][n]["once"] = True
    m = kin.Mechanism(k)
    T = m.pose({"bend": 60})
    assert list(m.joints) == ["bend"] and np.allclose(T["R_arm"], T["top"]) and np.allclose(T["arm"], T["top"]) and np.allclose(T["top"][:3, :3] @ [0, 1, 0], [0, .5, 3 ** .5 / 2])
    k["limits_deg"]["bend"]["drives"] = {"low": .5, "arm": .5}
    with pytest.raises(ValueError, match="once"):
        kin.Mechanism(k)
