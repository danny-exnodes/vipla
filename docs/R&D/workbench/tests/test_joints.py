"""Connector library: every joint goes in, holds, stays within the strain limit and keeps its walls; faulty joints are rejected."""
import functools
import json
import pathlib
import sys

import numpy as np
import pytest

WB = pathlib.Path(__file__).resolve().parent.parent
if str(WB) not in sys.path:
    sys.path.insert(0, str(WB))
import trimesh  # noqa: E402

from demo.build import DEFAULTS, build, check_motion, shapes  # noqa: E402
from wb import joints  # noqa: E402
from wb.joints import press_peg, prove, quarter_turn, servo_tray, snap_finger, split_peg, steel_pins  # noqa: E402

hex_peg = functools.partial(split_peg, hexagon=True)
ALL_JOINTS = [split_peg, hex_peg, steel_pins, quarter_turn, snap_finger, functools.partial(servo_tray, model="STS3032"), functools.partial(servo_tray, model="SCS0009")]
IDS = ["split_peg", "split_peg_hex", "steel_pins", "quarter_turn", "snap_finger", "servo_tray_STS3032", "servo_tray_SCS0009"]
TILTED = np.array([[0, 0, 1, 12.0], [1, 0, 0, -7.0], [0, 1, 0, 30.0], [0, 0, 0, 1]])


def ring_peg_for_test(d):
    """The old fault: a full ring instead of two lobes."""
    return joints._split_peg(np.eye(4), d, 6.0, 0.12, False, full_ring=True)


@pytest.mark.parametrize("make", ALL_JOINTS, ids=IDS)
def test_every_joint_proves_itself(make):
    r = prove(make(np.eye(4)))
    assert r["goes_in"] and r["holds"] and r["strain_ok"] and r["wall_ok"], r["problems"]


@pytest.mark.parametrize("d", [2.0, 2.5, 3.0, 4.0])
def test_split_peg_sizes(d):
    assert not prove(split_peg(np.eye(4), d=d))["problems"]


def test_press_peg_never_claims_a_catch():
    j = press_peg(np.eye(4))
    r = prove(j)
    assert "friction only" in j.notes and not r["holds"]
    assert r["goes_in"] and r["strain_ok"] and r["wall_ok"]
    assert r["free_ways"] == [[0, 0, -1]]                    # sideways the hole itself stops it


def test_steel_pins_are_free_along_their_axis_only():
    j = steel_pins(np.eye(4))
    assert "along the pins" in j.notes and prove(j)["free_ways"] == [[0, 0, -1]]


def test_full_ring_is_rejected():
    assert not prove(ring_peg_for_test(d=3.0))["goes_in"]


def test_too_stiff_is_rejected():
    assert not prove(split_peg(np.eye(4), length=2.0, catch=0.4))["strain_ok"]


def test_peg_without_catch_does_not_hold():                  # the hole is 0.05 wider than the peg: this lobe never reaches the wall
    assert not prove(split_peg(np.eye(4), catch=0.04))["holds"]


def test_unbent_peg_does_not_go_in():                        # the insertion test really sees the lobes
    j = split_peg(np.eye(4))
    j.bent = j.plug
    assert not prove(j)["goes_in"]


def test_lock_without_its_click_turns_back():                # lugs alone stop every pull, but not the turn back
    assert not prove(quarter_turn(np.eye(4), catch=0.05))["holds"]


def test_thin_finger_is_rejected():
    assert not prove(snap_finger(np.eye(4), thick=0.5))["wall_ok"]


def test_frame_moves_the_whole_joint():
    r = prove(split_peg(TILTED))
    assert not r["problems"]
    b = np.array(split_peg(TILTED).plug.bounding_box())
    assert b[3] == pytest.approx(18.0, abs=0.01)             # Z of the frame = world x


def test_demo_folder(tmp_path):
    build(DEFAULTS, tmp_path)
    man, kin, order = (json.loads((tmp_path / f"{n}.json").read_text(encoding="utf-8")) for n in ("manifest", "kinematics", "build-order"))
    names = {p["name"] for p in man["parts"]}
    assert names == {f.stem for f in (tmp_path / "stl").glob("*.stl")} == {n for b in kin["bodies"].values() for n in b["parts"]}
    assert all(trimesh.load(tmp_path / "stl" / p["file"]).is_watertight for p in man["parts"])
    assert kin["joints"]["lid"]["range"] == [0, 90]
    assert all(s["ok"] for s in order["order"]) and not order["parts_not_placed"]


def test_demo_lid_opens_and_its_catch_holds():
    r = check_motion(shapes(DEFAULTS))
    assert r["bent_worst_mm3"] <= 0.002                      # hook pressed out: free from 0 to 90 degrees
    assert r["catch_worst_mm3"] > 0.03 and r["catch_until_deg"] < 45      # as printed: stopped when it starts to open, free afterwards


def test_demo_passes(tmp_path):
    from wb import checks
    from wb.model import Model
    from wb.pairs import Engine
    build(DEFAULTS, tmp_path)
    assert checks.report(Engine(Model.load(tmp_path)))["ok"]


# ------------------------------------------------------------------ sizes of the demo and copies of its folder
@pytest.mark.parametrize("sizes,wall,left", [(dict(height=16, finger_length=14), "front wall below the window", "0.50 mm"), (dict(height=16, finger_length=14, wall=2.0, finger_catch=1.2), "front wall below the window", "0.10 mm"),
                                             (dict(cap_peg_length=5.4), "ear at the end of the hole", "0.30 mm"), (dict(cap_peg_d=4.0), "ear beside the hole", "0.49 mm"), (dict(wall=1.0, finger_catch=1.2), "wall behind the hook", "mm is left")])
def test_demo_refuses_sizes_that_leave_a_thin_wall(sizes, wall, left):
    from demo.build import checked
    with pytest.raises(ValueError, match=wall) as e:
        checked(sizes)
    assert left in str(e.value) and "0.6 mm is wanted" in str(e.value)


def test_demo_walls_agree_with_the_measured_ones():
    """Every size at both ends of its range and some mixtures: what checked() lets through has no wall under 0.6 mm by wb/bed.py, which knows nothing of these formulas."""
    from demo.build import PARAMS, checked
    from wb import bed
    rng, passed = np.random.default_rng(5), 0
    trials = [{}, dict(finger_length=14, height=16.2), dict(cap_peg_length=5.1), dict(cap_peg_length=5.8)] + [{n: v} for n, p in PARAMS.items() for v in (p["min"], p["max"])]
    trials += [{n: round(float(rng.choice([p["min"], p["max"], rng.uniform(p["min"], p["max"])])), 2) for n, p in PARAMS.items()} for _ in range(12)]
    for t in trials:
        try:
            p = checked(t)
        except ValueError:
            continue
        passed += 1
        assert not [s for m in ("box", "lid", "hinge_cap") for s in bed.thin_spots(shapes(p)["solids"][m])], t
    assert passed > 15


@pytest.mark.parametrize("where", ["R&D/tay", "R&D/upper-body/hand"])
def test_a_copy_of_the_demo_builds_unedited(tmp_path, where):
    """As the README says: copy the folder beside workbench/, run its build.py. No WB_MODULE, no PYTHONPATH, another current folder."""
    import os
    import shutil
    import subprocess
    skip = shutil.ignore_patterns("__pycache__", "out", "test-pieces")
    shutil.copytree(WB / "wb", tmp_path / "R&D/workbench/wb", ignore=skip)
    home = shutil.copytree(WB / "demo", tmp_path / where, ignore=skip)
    env = {k: v for k, v in os.environ.items() if k not in ("WB_MODULE", "PYTHONPATH")}
    run = lambda **more: subprocess.run([sys.executable, "-B", str(home / "build.py")], cwd=tmp_path, env=env | more, capture_output=True, text=True, timeout=300)
    r = run()
    assert r.returncode == 0, r.stderr[-500:]
    assert (home / "out/manifest.json").exists() and len(list((home / "out/stl").glob("*.stl"))) == 4
    shutil.rmtree(tmp_path / "R&D/workbench")
    r = run()
    assert r.returncode == 1 and "the folder workbench" in r.stderr and "Traceback" not in r.stderr
