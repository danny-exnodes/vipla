"""Faults that the check once passed as good, found by independent testers. One test per finding; the number is the one in fix-report.md."""
import json
import subprocess
import sys

import manifold3d as mf
import numpy as np
import pytest
from conftest import HERE, write_stl

from demo import build as demo
from wb import checks, escape, joints, load, model as shapes, order
from wb.kin import Mechanism, rot
from wb.model import Model
from wb.pairs import Engine, Store

I, UP = np.eye(4), [0, 0, 1]


def box(lo, hi):
    return mf.Manifold.cube(tuple(float(b - a) for a, b in zip(lo, hi))).translate(tuple(map(float, lo)))


def triangles(m, flip=False):
    q = m.to_mesh()
    t = np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)]
    return t[:, ::-1] if flip else t


def folder(root, rows, kin=None, order=None, **man):
    """rows: {name: (Manifold or corner coordinates, manifest fields)}"""
    (root / "stl").mkdir(parents=True, exist_ok=True)
    parts = []
    for n, (m, more) in rows.items():
        write_stl(root / f"stl/{n}.stl", triangles(m) if isinstance(m, mf.Manifold) else m)
        parts.append(dict(file=f"{n}.stl", name=n, link="pelvis", copies=1, what="resin", kind="frame") | more)
    (root / "manifest.json").write_text(json.dumps(dict(parts=parts, **man)), encoding="utf-8")
    for n, d in (("kinematics", kin), ("build-order", order)):
        if d is not None:
            (root / f"{n}.json").write_text(json.dumps(d), encoding="utf-8")
    return root


def check(root, level="quick"):
    with Engine(Model.load(root, root / "cache"), 3) as e:
        return checks.report(e, level)


def frame_and_shells(root, frame, copies=(), **shells):
    return check(folder(root, dict(base=(frame, {}), **{n: (m, dict(kind="shell", copies=2 if n in copies else 1)) for n, m in shells.items()})))


def grown(g, *boxes):
    """The union of the boxes, each side moved out by g."""
    return mf.Manifold.batch_boolean([box(np.subtract(lo, g), np.add(hi, g)) for lo, hi in boxes], mf.OpType.Add)


def one_step(root, solids, **step):
    m = Model.load(folder(root, {n: (g, {}) for n, g in solids.items()}, order=dict(order=[dict(step="peg", parts=["peg"]) | step])), root / "cache")
    return order.replay_step(m, 0)


# ------------------------------------------------------------------ 1, 5, 8, 7: loading and memory
def two_bodies(flip):
    return np.concatenate([triangles(box((0, 0, 0), (10, 10, 10))), triangles(box((26, 3, 3), (30, 7, 7)), flip)])


def test_01_small_reversed_body_is_turned_and_named(tmp_path):
    """The volume of the whole mesh is positive, so its sign says nothing about the small body; a reversed body cuts nothing."""
    r = check(folder(tmp_path, dict(a=(two_bodies(True), {}), b=(box((28, 2, 2), (34, 8, 8)), {}))))
    assert [(c["a"], c["b"], c["mm3"]) for c in r["static"]] == [("a", "b", 32.0)] and not r["ok"]
    assert "part a: 1 of 2 surfaces of the mesh inside-out, turned outward for the tests" in r["problems"]


@pytest.mark.parametrize("flip", [False, True])
def test_01_a_cavity_stays_a_cavity(tmp_path, flip):
    """The wall of a cavity points inward and is right. A body inside the cavity is not a cavity, whichever way it points."""
    hollow = [triangles(box((0, 0, 0), (20, 20, 20))), triangles(box((4, 4, 4), (16, 16, 16)), True)]
    write_stl(tmp_path / "a.stl", np.concatenate(hollow))
    _, m, problem = shapes.load_solid(tmp_path / "a.stl", tmp_path)
    assert m.volume() == pytest.approx(8000 - 1728) and problem == ""
    write_stl(tmp_path / "b.stl", np.concatenate([*hollow, triangles(box((8, 8, 8), (12, 12, 12)), flip)]))
    _, m, problem = shapes.load_solid(tmp_path / "b.stl", tmp_path)
    assert m.volume() == pytest.approx(8000 - 1728 + 64) and ("inside-out" in problem) == flip


def test_05_two_solids_with_one_name_are_refused(tmp_path):
    f = folder(tmp_path / "x", dict(a=(box((0, 0, 0), (10, 10, 10)), {}), b=(box((5, 5, 5), (15, 15, 15)), {})))
    man = json.loads((f / "manifest.json").read_text(encoding="utf-8"))
    man["parts"].append(man["parts"][1] | dict(name="a"))
    (f / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    with pytest.raises(ValueError, match="one name to two solids: a"):
        Model.load(f, tmp_path)
    f = folder(tmp_path / "y", dict(a=(box((40, 0, 0), (50, 10, 10)), dict(copies=2)), R_a=(box((0, 0, 0), (10, 10, 10)), {}), b=(box((5, 5, 5), (15, 15, 15)), {})))
    with pytest.raises(ValueError, match="one name to two solids: R_a"):
        Model.load(f, tmp_path)


def test_08_cache_file_of_another_shape_is_not_used(tmp_path):
    for n, s in (("a", 10), ("b", 4)):
        write_stl(tmp_path / f"{n}.stl", triangles(box((0, 0, 0), (s, s, s))))
    a, b = (shapes.load_solid(tmp_path / f"{n}.stl", tmp_path)[0] for n in "ab")
    shapes.mesh_path(a, tmp_path).write_bytes(shapes.mesh_path(b, tmp_path).read_bytes())
    assert shapes.load_solid(tmp_path / "a.stl", tmp_path)[1].volume() == pytest.approx(1000)
    np.savez(shapes.mesh_path(a, tmp_path), V=np.zeros((0, 3), np.float32), T=np.zeros((0, 3), np.uint32), flipped=False)
    assert shapes.load_solid(tmp_path / "a.stl", tmp_path)[1:] [1] == ""


def test_07_damaged_memory_is_started_again(tmp_path):
    (tmp_path / "pairs.sqlite").write_text("not a database" * 100)
    s = Store(tmp_path)
    s.remember(b"k", 1)
    assert s.recall([b"k"]) == {b"k": 1}


def test_07_shape_gone_from_the_cache_is_written_again(tmp_path):
    """The workers read the shapes from the cache, not from memory."""
    m = Model.load(folder(tmp_path, dict(block=(SOLID, {}), peg=(PEG, {})), order=dict(order=[dict(step="peg", parts=["peg"], way_out_world=[0, 1, 0])])), tmp_path / "cache")
    with Engine(m, 2, store=tmp_path) as e:
        shapes.mesh_path(m.parts["block"].sha, m.cache).unlink()
        assert order.replay(m, e)[0]["ok"] is False


def test_07_a_check_that_breaks_off_is_no_verdict(tmp_path):
    """Exit code 1 means 'problems found'. A servo nobody knows stops the load check."""
    f = folder(tmp_path, dict(a=(box((0, 0, 0), (10, 10, 10)), dict(what="Feetech STS9999"))), kin=dict(joints={"lid": dict(parent="pelvis", child="lid", point=[0, 0, 0], axis=[0, 0, 1])}, bodies={"pelvis": {"parts": ["a"]}}))
    p = subprocess.run([sys.executable, str(HERE.parent / "wb.py"), "check", str(f), "--jobs", "1"], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert p.returncode == 2 and "no verdict" in p.stderr and "STS9999" in p.stderr and "Traceback" not in p.stderr


# ------------------------------------------------------------------ 3, 4: what the files say about the module
@pytest.mark.parametrize("copies,middle,text", [(1, [], "right one is missing"), (2, ["a"], "in the middle, once"), (2, [], None), (1, ["a"], None)])
def test_03_missing_right_part_is_a_problem(tmp_path, copies, middle, text):
    kin = dict(joints={}, bodies={"thigh": {"parts": ["a"]}}, sides=dict(middle=middle))
    m = Model.load(folder(tmp_path, dict(a=(box((10, 0, 0), (20, 10, 10)), dict(copies=copies))), kin=kin), tmp_path / "cache")
    got = checks.one_sided(m)
    assert (not got) if text is None else len(got) == 1 and text in got[0]


def test_03_reference_has_all_its_sides(lower):
    assert checks.one_sided(lower) == []


@pytest.mark.parametrize("gap,state", [(0, "gone"), (-.01, "shrunk"), (-.05, None)])
def test_04_press_fit_that_is_gone_is_a_problem(tmp_path, gap, state):
    """5 mm3 on record: 10 x 10 mm pressed by 0.05."""
    r = check(folder(tmp_path, dict(a=(box((0, 0, 0), (10, 10, 10)), {}), b=(box((10 + gap, 0, 0), (20, 10, 10)), {})), press_fits=[["a", "b", 5.0]]))
    assert [p.split(":")[0] for p in r["problems"]] == ([f"press fit on record has {state}"] if state else [])


# ------------------------------------------------------------------ 2, 6: motion
def test_02_unequal_legs_are_tried(lower, mech):
    """The table of the module speaks of legs that bend alike. The testers' poses are all left out as forbidden now, and the full check goes along that border with unequal legs."""
    for q in ({"L.knee": 90, "R.knee": 89}, {"L.knee": 90, "R.knee": 85}, {"L.knee": 90, "R.knee": 90, "R.hip_pitch": 5}, {"L.hip_pitch": 10, "R.hip_pitch": 10, "L.hip_roll": -5, "R.hip_roll": -5, "L.knee": 90, "R.knee": 89}):
        assert checks.forbidden(lower.kin, q), q
    assert not checks.forbidden(lower.kin, {"L.knee": 90}) and not checks.forbidden(lower.kin, {"L.hip_pitch": 35, "L.knee": 25, "R.hip_pitch": -10, "R.knee": 10})
    use, _ = checks.poses(mech, "full")
    unequal = [q for q in use if min(q.get("L.knee", 0), q.get("R.knee", 0)) > 10 and q.get("L.knee") != q.get("R.knee")]
    assert len(unequal) > 100 and any("both_knees_alike" in t for t in checks.untested(lower, mech))


def test_06_overlap_in_another_place_is_not_excused(tmp_path):
    """b is pressed 25 mm3 into wall 1 at rest and turns 90 deg into wall 2, by the same volume."""
    a = box((10, -5, 0), (12, 5, 10)) + box((-5, 10, 0), (5, 12, 10))
    b = box((5, -2.5, 0), (10.5, 2.5, 10))
    kin = dict(joints={"arm": dict(parent="pelvis", child="arm", point=[0, 0, 0], axis=[0, 0, 1])}, limits_deg={"arm": {"range": [0, 90]}}, bodies={"pelvis": {"parts": ["a"]}, "arm": {"parts": ["b"]}})
    r = check(folder(tmp_path, dict(a=(a, {}), b=(b, {})), kin=kin, press_fits=[["a", "b", 25.0]]))
    assert not r["ok"] and [c["added_mm3"] for c in r["motion"]["contacts"]] == [pytest.approx(25, abs=0.01)]


# ------------------------------------------------------------------ 9, 10, 11, 16, 17, 21: ways out
T_HOOK = ((-2, -2, 3), (2, 2, 12)), ((-4, -4, 3), (4, 4, 5))
PLATE = box((-20, -20, -3), (20, 20, 0))


@pytest.mark.parametrize("g", [.1, .2, .3])
def test_09_hooked_pair_leaves_together_at_any_play(tmp_path, g):
    r = frame_and_shells(tmp_path, PLATE, A=grown(0, *T_HOOK), B=box((-6, -6, .5), (6, 6, 8)) - grown(g, *T_HOOK))
    assert "A + B" in r["escape"]["loose"] and not r["ok"]


def test_10_loose_unit_inside_a_larger_group(tmp_path):
    """A sits in a split block, a band keeps the halves together: the four lift off as one. D only touches the band and is held by E, which the frame holds."""
    head = ((-2, -2, 2), (2, 2, 4)), ((-1, -1, 2), (1, 1, 12))
    block = (box((-5, -5, 0), (5, 5, 8)) + box((-6, -6, 3), (6, 6, 4))) - grown(.05, *head)
    band = box((-7, -7, 2), (7, 7, 6)) - grown(.05, ((-5, -5, -1), (5, 5, 9)), ((-6, -6, 3), (6, 6, 4)))
    cage = box((8.5, -6, 0), (16, 6, 10)) - box((8.9, -4.1, .4), (14.1, 4.1, 8.1)) - box((7, -1.5, 2.5), (10, 1.5, 5.5))
    r = frame_and_shells(tmp_path, PLATE + cage, A=grown(0, *head), B1=block ^ box((-9, -9, -9), (0, 9, 20)), B2=block ^ box((0, -9, -9), (9, 9, 20)), C=band,
                         D=box((7.02, -1, 3), (12, 1, 5)), E=box((9, -4, .5), (14, 4, 8)) - box((8, -1.05, 2.95), (13, 1.05, 5.05)))
    assert "A + B1 + B2 + C" in r["escape"]["loose"], r["escape"]           # with D it can also slide off sideways


def test_11_middle_part_leaves_with_both_sides(tmp_path):
    fence = box((-14, -8, -3), (14, 8, 3)) - box((-10.05, -3.05, 0), (10.05, 3.05, 4))
    r = frame_and_shells(tmp_path, fence, copies=["side"], mid=box((-6, -2, 3), (6, 2, 5)), side=box((3, -3, 1), (10, 3, 8)) - box((2, -2.05, 2.95), (6.05, 2.05, 5.05)))
    assert r["escape"]["loose"] == ["mid + side + R_side"], r["escape"]


CUP = box((-5, -5, -5), (5, 5, 5)) - box((-2.1, -2.1, -3), (2.1, 2.1, 6))


@pytest.mark.parametrize("z", [-3.0, -3.0005, -3.001, -3.01])
def test_16_a_part_drawn_into_its_floor_is_loose(tmp_path, z):
    r = frame_and_shells(tmp_path, CUP, peg=box((-2, -2, z), (2, 2, 7)))
    assert r["escape"]["loose"] == ["peg"] and r["escape"]["no_positive_catch"] == []


def test_16_a_pressed_pin_still_counts_as_pressed(tmp_path):
    r = frame_and_shells(tmp_path, CUP, peg=box((-2, -2, -2.9), (2, 2, 7)) + box((-2.11, -.2, -2), (2.11, .2, -1)))
    assert r["escape"]["loose"] == [] and r["escape"]["no_positive_catch"] == ["peg: only the press fit in base holds it"]


def test_17_a_turn_that_goes_on_is_not_called_complete(tmp_path):
    """Bayonet: the slots of the lid stand 45 deg away, the search turns 10 deg."""
    rod = lambda r, z0, z1: mf.Manifold.cylinder(z1 - z0, r, r, 48).translate((0, 0, z0))
    wing, bore = ((-3, -.5, 0), (3, .5, 1)), rod(1.005, -9, 9)
    lid = rod(5, 1.005, 2) - bore - grown(.1, wing, ((-3, -.5, 0), (3, .5, 4))).rotate((0, 0, 45))
    base = rod(5, -2, -.005) - bore + (rod(5, -.5, 1.5) - rod(3.3, -1, 3)) + lid
    m = Model.load(folder(tmp_path, dict(base=(base, {}), bar=(rod(1, -3, 5) + grown(0, wing), {}))), tmp_path / "cache")
    r = escape.escape(m, ["bar"], step=0.1, far=2.0, turn=True)
    assert not r["out"] and not r["complete"] and r["positions"] < 30000


def test_21_the_report_says_how_far_a_part_moves(tmp_path):
    room = box((-5, -5, -5), (5, 5, 9)) - box((-2.1, -2.1, -3), (2.1, 2.1, 4.3))
    r = frame_and_shells(tmp_path, room, peg=box((-2, -2, -2.95), (2, 2, 1)))
    assert "loose: peg can move 3 mm without bending anything" in r["problems"]


# ------------------------------------------------------------------ 12, 13, 14, 15, 20: build order
SOLID = box((-5, -5, -5), (5, 5, 5)) - box((-2.1, -2.1, -3), (2.1, 2.1, 6))
PEG = box((-2, -2, -2.9), (2, 2, 7))
SNAP = [dict(part="peg", hook="catch", bend_mm=.3, strain_percent=2)]


def test_12_a_hook_does_not_carry_the_part_through_a_wall(tmp_path):
    x = one_step(tmp_path, dict(block=SOLID, peg=PEG), way_out_world=[0, 1, 0], snap=SNAP)
    assert x["ok"] is False and x["between"] == ["peg", "block"] and x["worst_mm3"] > 10


@pytest.mark.parametrize("bend,ok", [(.3, True), (.1, False), (None, None)])
def test_12_a_real_hook_may_bend_as_far_as_it_says(tmp_path, bend, ok):
    """The hook stands 0.25 mm over the edge of its hole."""
    block, peg = SOLID - box((2, -1, -2), (2.5, 1, -1)), box((-2, -2, -2.9), (2, 2, 7)) + box((2, -.9, -1.9), (2.35, .9, -1.1))
    x = one_step(tmp_path, dict(block=block, peg=peg), way_out_world=UP, snap=[dict(part="peg", hook="catch", strain_percent=2) | ({} if bend is None else dict(bend_mm=bend))])
    assert x["ok"] is ok, x
    assert (x["hook_between"] == ["peg", "block"]) == (ok is not False) and ("bend_mm" in x["note"]) == (bend is None)


def test_12_reference_taken_apart_the_wrong_way(lower):
    """Every way of the reference turned round: only plain pins in through holes may pass, no step with a hook."""
    turned = [{**s, "way_out_world": [-v for v in s["way_out_world"]]} if s.get("way_out_world") else s for s in lower.order["order"]]
    m = Model(lower.root, lower.cache, lower.parts, lower.solids, lower.kin, {**lower.order, "order": turned}, lower.missing)
    with Engine(m, 6) as e:
        good = [x for x in order.replay(m, e) if x["ok"]]
    assert not [x["step"] for x in good if x["snap"]] and all(len(x["parts"]) == 1 for x in good) and len(good) == 4


def shift(*v):
    M = np.eye(4)
    M[:3, 3] = v
    return M.tolist()


CLOSED = box((-5, -5, -5), (5, 5, 5)) - box((-2.1, -2.1, -3), (2.1, 2.1, 3))


@pytest.mark.parametrize("path,ok,note", [([shift(0, 0, 0)], None, "ends before"), ([shift(0, 0, 0), shift(.05, 0, 0)], None, "ends before"), ([shift(0, 0, 0), shift(0, 0, 40)], False, ""),
                                          ([shift(0, 0, 40), shift(0, 0, 0)], None, "does not start"), ([np.diag([.1, .1, .1, 1]).tolist()], None, "only turn and shift"), ([[1, 2], [3]], None, "only turn and shift")])
def test_13_a_path_must_lead_out_without_jumps(tmp_path, path, ok, note):
    x = one_step(tmp_path, dict(block=CLOSED, peg=box((-2, -2, -2.9), (2, 2, 2))), path=path)
    assert x["ok"] is ok and note in x["note"], x


def test_13_turns_between_places_are_filled_in_round_the_part():
    c = np.array([50.0, 0, 0])
    P, note = order._path([I, rot(c, np.array(UP, float), 90)], [(c - 1, c + 1)], [])
    assert note == "" and max(np.linalg.norm(M[:3, :3] @ c + M[:3, 3] - c) for M in P) < 1e-9 and len(P) > 5


def test_14_a_long_way_is_followed_to_its_end(tmp_path):
    """The tube is closed 80 mm further up."""
    tube = box((-5, -5, -5), (5, 5, 90)) - box((-2.1, -2.1, -3), (2.1, 2.1, 80))
    x = one_step(tmp_path, dict(block=tube, peg=box((-2, -2, -2.9), (2, 2, 2))), way_out_world=UP)
    assert x["ok"] is False and x["at_mm"] > 77


def test_15_the_list_of_the_old_module_is_not_used_for_another(tmp_path):
    text, far = "upper rod snapped on its crank (bench) (hooks bent)", box((90, 0, 0), (91, 1, 1))
    lid = box((-5, -5, 7.1), (5, 5, 8))
    m = Model.load(folder(tmp_path, {n: (g, {}) for n, g in dict(block=SOLID, peg=PEG, lid=lid, ankle_horn_upper=far, ankle_ball_pin_upper=far.translate((5, 0, 0))).items()},
                          order=dict(order=[dict(step="lid", parts=["lid"], way_out_world=UP), dict(step=text, parts=["peg"], way_out_world=UP)])), tmp_path / "cache")
    x = order.replay_step(m, 1)
    assert x["ok"] is False and x["between"] == ["peg", "lid"] and not x["against_listed"]


def test_15_use_of_the_list_is_said(lower_quick):
    assert any("order_against.json" in t and "27, 33" in t for t in lower_quick["not_tested"])


@pytest.fixture(scope="module")
def lower_quick(lower):
    with Engine(lower, 6) as e:
        return checks.report(e)


@pytest.mark.parametrize("step,what", [(dict(step="x", way_out_world=UP), "parts"), (dict(step="x", parts=["peg"], way_out_world=[0, 0, 0]), "way_out_world"), (dict(step="x", parts=["peg"], way_out_world=UP, snap=[{}]), "snap"), ("x", "step")])
def test_20_a_broken_step_is_named_and_the_rest_is_tested(tmp_path, step, what):
    f = folder(tmp_path, dict(block=(SOLID, {}), peg=(PEG, dict(kind="shell"))), order=dict(order=[dict(step="good", parts=["peg"], way_out_world=UP), step]))
    r = check(f)
    assert any(p.startswith("order: step 2 ") and p.endswith(f": {what} is missing or cannot be read") for p in r["problems"]) and r["order"]["steps"] == 2 and "load" in r


# ------------------------------------------------------------------ 18, 19: weight
def test_18_largest_load_is_searched(lower):
    """The testers found 1.072 kg cm in the knee, 0.673 in the hip roll, 0.062 and 0.075 in the ankle; the corners of the joints alone gave 0.994 and 0.65."""
    with Engine(lower, 6) as e:
        s = checks.torques(e, "full")["servos"]
        assert any("one at a time" in t for t in checks.torques(e)["not_tested"])
    got = {n: s["L." + n]["servo_kgcm"] for n in ("knee", "hip_roll", "ankle_upper", "ankle_lower", "hip_pitch")}
    assert got["knee"] >= 1.072 and got["hip_roll"] >= .673 and got["ankle_upper"] >= .062 and got["ankle_lower"] >= .075 and got["hip_pitch"] >= .85, got
    q = s["L.knee"]["q"]
    assert load.torques(lower, Mechanism(lower.kin), q)["L.knee"]["servo_kgcm"] == pytest.approx(got["knee"], abs=.002)


@pytest.mark.parametrize("what,grams", [("Steel pin 3 mm", 7.85), ("steel pin 3 x 10, pressed into resin boss", 7.85), ("aluminium horn 18 x 2", 2.7), ("bought: bearing 684ZZ 4 x 9 x 4", 7.85), ("resin sleeve between the bearings", 1.15),
                                        ("bought: servo Feetech STS3032", 20.6), ("bought: feetech sts3032", 20.6), ("tough resin; carries a steel pin", 1.15), ("a lid", 1.15)])
def test_19_material_does_not_hang_on_the_wording(what, grams):
    assert load.mass(shapes.Part("a", "b", 1, "", "", "", "", what, None, True, ""), 1000.0) == pytest.approx(grams)


def test_19_part_without_a_material_is_named(tmp_path):
    kin = dict(joints={"lid": dict(parent="pelvis", child="lid", point=[0, 0, 0], axis=[0, 0, 1])}, limits_deg={"lid": {"range": [0, 5]}}, bodies={"pelvis": {"parts": ["a", "b"]}})
    r = check(folder(tmp_path, dict(a=(box((0, 0, 0), (1, 1, 1)), dict(what="bought: clip 7")), b=(box((5, 0, 0), (6, 1, 1)), {})), kin=kin))
    assert "load: the text names no material, counted as resin: a" in r["not_tested"]


# ------------------------------------------------------------------ 22, 30: walls and sizes of the demo
def test_22_walls_are_named_as_not_measured(tmp_path):
    assert any("how thick" in t for t in check(folder(tmp_path, dict(a=(box((0, 0, 0), (10, 10, .1)), {}))))["not_tested"])


@pytest.mark.parametrize("change", [dict(wall=1.0), dict(finger_catch=1.2), dict(cap_peg_d=4.0), dict(lid_thick=.1), dict(finger_width=.3), dict(widht=80), dict(gap=0), dict(gap=.05), dict(wall=.2), dict(wall="1.6"), dict(wall=float("nan"))])
def test_22_30_demo_refuses_sizes_it_cannot_make(tmp_path, change):
    """The first three lie inside their ranges but leave 0.35, 0.55 and 0.49 mm."""
    with pytest.raises(ValueError, match=next(iter(change))):
        demo.build(change, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_22_wall_behind_the_hook_is_what_the_mesh_has():
    p = demo.DEFAULTS
    y = p["depth"] / 2
    line = demo.shapes(p)["solids"]["box"] ^ box((0, 0, p["height"] + p["gap"] - p["finger_length"] - .3), (.01, y + 9, p["height"] + p["gap"] - p["finger_length"] - .29))
    b = max((g.bounding_box() for g in line.decompose()), key=lambda b: b[4])
    assert b[4] - b[1] == pytest.approx(p["wall"] + p["gap"] - p["finger_catch"] - .15, abs=1e-3)


# ------------------------------------------------------------------ 24, 25, 31: words
@pytest.mark.parametrize("text", ["M3x8", "M 3", "M3", "nut2", "bolt2", "vít2", "ốc2", "locknut", "hexnut", "setscrew", "thumbscrews", "superglue", "kneeBolt", "pinScrew", "kneeScrew", "bolting", "unthreaded", "Self-Tapping", "tapped hole", "helicoil",
                                  "heat-set insert", "cyanoacrylate", "loctite", "cement", "bu lông", "bu-lông", "bulông", "tán", "êcu", "dán", "băng dính", "bat vit", "oc vit", "vi\u0301t", "o\u0302\u0301c", "knee_nut2", "hex nuts"])
def test_25_words_are_found(text):
    assert checks.found_words(f"held by {text}, then closed")


@pytest.mark.parametrize("text", ["screen", "minute", "children", "Karen", "donut", "walnut", "nutation", "glucose", "STM32", "kẹo", "rên", "M-shaped", "phân tán", "M2.component"[:1], "cylinder", "tapered"])
def test_25_other_words_pass(text):
    assert checks.found_words(f"part {text} here") == []


def test_24_every_text_of_the_files_is_read(tmp_path):
    a = dict(a=(box((0, 0, 0), (1, 1, 1)), {}))
    kin = dict(joints={"j": dict(parent="pelvis", child="x", point=[0, 0, 0], axis=[0, 0, 1], catch=dict(parts=["a", "a"], until_deg=5, note="with a screw"))}, bodies={"pelvis": dict(what="bolted", parts=["a"])})
    o = dict(base="glued", bought_or_joined_parts="nuts", order=[dict(step="s", parts=["a"], group="threaded", snap=[dict(part="a", hook="epoxy")])])
    m = Model.load(folder(tmp_path, a, kin=kin, order=o, note="adhesive"), tmp_path / "cache")
    text = "\n".join(checks.words(m))
    assert all(w in text for w in ("adhesive", "screw", "bolt", "glue", "nut", "thread", "epoxy")), text


def test_31_a_found_word_is_to_be_read_by_a_person(tmp_path):
    """The word alone cannot tell 'motor M2' from a thread M2, so the text says how it was found."""
    r = check(folder(tmp_path, dict(a=(box((0, 0, 0), (1, 1, 1)), dict(what="resin, no screws")))))
    assert r["problems"] == ["forbidden word in a: screw (found by the word alone, read the text)"]


# ------------------------------------------------------------------ 23, 26, 27, 28, 29: connectors
@pytest.mark.parametrize("width,ok", [(.2, False), (.5, False), (.6, True)])
def test_23_narrow_finger_is_refused(width, ok):
    assert joints.prove(joints.snap_finger(I, width=width))["wall_ok"] is ok


@pytest.mark.parametrize("make", [joints.split_peg, joints.press_peg, joints.steel_pins, joints.quarter_turn, joints.snap_finger, joints.servo_tray])
def test_26_scaled_frame_is_refused(make):
    shear = np.eye(4)
    shear[0, 1] = .2
    for F in (np.diag([.5, .5, .5, 1.]), np.diag([2., 2, 2, 1]), np.diag([1., 1, .5, 1]), shear):
        with pytest.raises(ValueError, match="only turn, shift or mirror"):
            make(F)
    make(np.diag([-1., 1, 1, 1]))


@pytest.mark.parametrize("r,ok", [(4, False), (4.5, False), (5, False), (6, True), (7.4, True)])
def test_27_finger_that_runs_into_the_core(r, ok):
    assert (joints.quarter_turn(I, r=r).faults == []) is ok


def test_28_small_catch_is_said_in_mm():
    r = joints.prove(joints.split_peg(I, catch=.08))
    assert r["catch_mm"] == pytest.approx(.03) and "0.03 mm" in r["remarks"][0]
    assert joints.prove(joints.quarter_turn(I, catch=.12))["remarks"] and not joints.prove(joints.split_peg(I))["remarks"]


@pytest.mark.parametrize("rib,ok", [(1.0, False), (.3, False), (.05, True)])
def test_29_ribs_have_a_limit(rib, ok):
    r = joints.prove(joints.press_peg(I, rib=rib))
    assert r["goes_in"] is ok and "the way in is tested without the ribs" in r["remarks"]
