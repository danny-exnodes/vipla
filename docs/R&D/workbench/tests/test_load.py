import json

import numpy as np
import pytest

from wb import load
from wb.pairs import Engine


def test_hip_torque(lower, mech):                    # hip-pelvis/out-frame/load.json
    assert load.torques(lower, mech, {"L.hip_pitch": 45})["L.hip_pitch"]["kgcm"] == pytest.approx(1.72, abs=0.05)
    assert abs(load.torques(lower, mech, {"L.hip_roll": 20})["L.hip_roll"]["kgcm"]) == pytest.approx(1.44, abs=0.05)


LEG = ("thigh", "knee_block", "shin", "ankle_cross", "foot", "servo_knee", "horn_knee", "rod_knee", "servo_ankle_upper", "servo_ankle_lower", "horn_ankle_upper", "horn_ankle_lower",
       "rod_ankle_upper", "rod_ankle_lower", "front_slide", "slide_wire")


def test_leg_mass_explains_the_old_table(lower):
    """load.json says 222.2 g. It took these resin parts for steel because 'horn' is in their name; with that error put back the old value returns."""
    W = load.bodies(lower)
    leg = sum(W[b][0] for b in LEG)
    wrong = ("horn_cap", "ankle_horn_upper", "ankle_horn_lower", "ankle_cup_upper_horn", "ankle_cup_lower_horn")
    assert all("resin" in lower.parts[n].what.split(";")[0] for n in wrong)
    assert leg == pytest.approx(211.9, abs=0.1)
    assert leg + sum(lower.solids[n].volume() for n in wrong) * (load.STEEL - load.RESIN) == pytest.approx(222.2, abs=0.1)


def test_linkage_factor_matches_the_old_ratio(lower, mech):
    """The old factor times the old torque = what the servo can hold at the joint; it depends on the links only."""
    r = load.torques(lower, mech, {"L.hip_pitch": 45})["L.hip_pitch"]
    assert abs(r["factor"] * r["kgcm"]) == pytest.approx(1.72 * 1.76, abs=0.03)
    r = load.torques(lower, mech, {"L.hip_roll": 20})["L.hip_roll"]
    assert abs(r["factor"] * r["kgcm"]) == pytest.approx(1.44 * 2.28, abs=0.03)


def test_right_side_is_the_same(lower, mech):
    q = {"hip_pitch": 30, "hip_roll": 10, "knee": 40, "ankle_pitch": 10, "ankle_roll": 5}
    r = load.torques(lower, mech, {f"{s}.{n}": v for s in "LR" for n, v in q.items()})
    assert len(r) == 11
    for n, v in r.items():
        if n.startswith("L."):
            for k, x in v.items():
                assert r["R." + n[2:]][k] == pytest.approx(x, abs=0.01)


def test_knee_by_hand(lower, mech):
    """Moment of everything below the knee about the two knee axes, worked out directly."""
    q = {"L.knee": 90}
    T, W = mech.pose(q), load.bodies(lower)
    c = {b: T[b][:3, :3] @ W[b][1] + T[b][:3, 3] for b in W}
    ax = lambda n, b: (T[b][:3, :3] @ mech.ax[n][0] + T[b][:3, 3], T[b][:3, :3] @ mech.ax[n][1])
    turn = lambda bodies, p, u: sum(W[b][0] * np.cross(c[b] - p, [0, 0, -1]) @ u for b in bodies) * 1e-4
    low = [b for b in LEG if "ankle" in b or b in ("shin", "foot")]
    by_hand = -(turn([*low, "knee_block"], *ax("knee_upper", "thigh")) + turn(low, *ax("knee_lower", "knee_block"))) / 2
    assert load.torques(lower, mech, q)["L.knee"]["kgcm"] == pytest.approx(by_hand, abs=0.03)      # links and cover add a little


def test_material_comes_from_the_text(lower):
    m = lambda n: load.mass(lower.parts[n], 1000.0)
    assert m("slide_stop") == m("horn_cap") == m("hip_yoke") == m("ankle_cup_upper_horn") == pytest.approx(1.15)
    assert m("knee_horn") == m("knee_link") == m("slide_wire") == m("bearing_roll_rear") == m("roll_crank_pin") == pytest.approx(7.85)
    assert m("pitch_servo") == 20.6 and m("ankle_servo_upper") == 13.2


def test_no_weight_on_the_waist_axis(lower, mech):
    assert abs(load.torques(lower, mech, {})["waist_yaw"]["kgcm"]) < 1e-6


NAMES = ("hip_pitch", "hip_roll", "knee", "ankle_upper", "ankle_lower")
OLD_SEARCH = {  # kg cm on the shafts of the left leg by the code of 24 Dec 02:40, which calculated every pose again for these masses
    "as it is": (lambda b, g: g, (.887, .686, 1.076, .062, .075)), "each foot 20 g heavier": (lambda b, g: g + 20 * (b == "foot"), (1.065, .802, 1.41, .098, .12)),
    "each foot half": (lambda b, g: g * (.5 if b == "foot" else 1), (.737, .588, .794, .031, .038)), "each thigh x 1.3": (lambda b, g: g * (1.3 if b == "thigh" else 1), (.911, .71, 1.076, .062, .075))}


def test_the_reference_after_a_changed_mass(lower, mech, tmp_path):
    """The largest loads are those of the old search, the right leg shows them too, and after the first time the grid of poses is not calculated again."""
    with Engine(lower, 5, store=tmp_path) as e:
        W, new, run = load.bodies(lower), [], e.run
        e.run = lambda f, jobs, **k: (r := run(f, jobs, **k), new.append(r[1] if f is load.grid_run else 0))[0]
        for name, (change, want) in OLD_SEARCH.items():
            heavy = {b: (change(b.removeprefix("R_"), g), c) for b, (g, c) in W.items()}
            new.clear()
            got = load.largest(e, heavy)
            assert sum(new) == 0 or name == "as it is", name
            for n, v in zip(NAMES, want):
                assert got["L." + n][0]["servo_kgcm"] == pytest.approx(v, abs=.001) and got["R." + n][0]["servo_kgcm"] == got["L." + n][0]["servo_kgcm"], (name, n)
                for s in ("L.", "R."):                       # the pose that is named really gives that load
                    assert load.torques(lower, mech, got[s + n][1], heavy)[s + n]["servo_kgcm"] == pytest.approx(v, abs=.0011), (name, s + n)
