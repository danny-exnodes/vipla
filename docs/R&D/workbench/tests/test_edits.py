"""Edit by hand: cut, add, set a connector between two parts. The robot of these tests is made of blocks:
hub (once) with a plate on each side of it, all in the pelvis; leg and cap on it (left and right), in the thigh, which swings about X."""
import dataclasses
import hashlib
import json
import math
import pathlib
import re

import manifold3d as mf
import numpy as np
import pytest
from conftest import HERE, write_stl

from wb import api_params, checks, edits
from wb.joints import split_peg
from wb.kin import Mechanism
from wb.model import _STL, Model, load_solid
from wb.pairs import Engine

DEMO = HERE.parent / "demo/out"
BLOCKS = {  # name: (low corner, high corner, body, copies)
    "hub": ((-20, -10, 0), (20, 10, 10), "pelvis", 1), "plate": ((4, -8, 10), (18, 8, 18), "pelvis", 2),
    "leg": ((25, -10, -40), (45, 10, -20), "thigh", 2), "cap": ((25, -10, -20), (45, 10, -10), "thigh", 2), "foil": ((25, -10, -41.5), (45, 10, -40), "thigh", 2),
}
UP, DOWN = np.eye(4), np.diag([1.0, -1, -1, 1])


def at(x, y, z, turn=UP):
    F = np.array(turn, float)
    F[:3, 3] = x, y, z
    return F.tolist()


def triangles(m):
    q = m.to_mesh()
    return np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)]


def robot_folder(root, **other):
    """other: more or changed solids by name; the body of a new one is that of the leg."""
    root = pathlib.Path(root)
    (root / "stl").mkdir(parents=True)
    parts = []
    for n, (lo, hi, body, copies) in BLOCKS.items():
        m = other.get(n, mf.Manifold.cube(tuple(np.subtract(hi, lo).tolist())).translate(lo))
        write_stl(root / f"stl/{n}.stl", triangles(m))
        parts.append(dict(file=f"{n}.stl", name=n, colour="white", link=body, kind="frame", module="test", what=f"block {n}", copies=copies, watertight=True, bodies=1, volume_mm3=round(m.volume(), 1), triangles=m.num_tri()))
    kin = dict(sides="left and mirrored right", joints=dict(swing=dict(parent="pelvis", child="thigh", point=[35, 0, -5], axis=[1, 0, 0])), limits_deg=dict(swing=dict(range=[-60, 60])),
               bodies={b: dict(parts=[n for n, v in BLOCKS.items() if v[2] == b]) for b in ("pelvis", "thigh")})
    order = dict(order=[dict(step="plate on the hub", parts=["plate"], way_out_world=[0, 0, 1], ok=True), dict(step="cap on the leg", parts=["cap"], way_out_world=[0, 0, 1], against=["leg"], ok=True)], parts_not_placed=[])
    for n, d in (("manifest", dict(parts=parts)), ("kinematics", kin), ("build-order", order)):
        (root / f"{n}.json").write_text(json.dumps(d), encoding="utf-8")
    return root


@pytest.fixture(scope="module")
def robot_root(tmp_path_factory):
    return robot_folder(tmp_path_factory.mktemp("robot") / "out")


@pytest.fixture(scope="module")
def robot(robot_root):
    return Model.load(robot_root)


def fingerprint(folder):
    return {str(f.relative_to(folder)): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(pathlib.Path(folder).rglob("*")) if f.is_file()}


def volumes(m):
    return {n: g.volume() for n, g in m.solids.items()}


def whole(folder, *names):
    """Read back from the files: closed, one body, nothing repaired."""
    for n in names:
        _, m, problem = load_solid(folder / f"stl/{n}.stl")
        assert m is not None and problem == "" and len(m.decompose()) == 1, (n, problem)


def refused(model, tmp_path, *es):
    with pytest.raises(edits.Refused) as e:
        edits.apply(model, list(es), tmp_path / "new")
    assert not (tmp_path / "new").exists()
    return str(e.value)


PEG = dict(op="add", part="leg", shape="split_peg", frame=at(35, 0, -20), size={}, other_part="cap")


# ------------------------------------------------------------------ boxes and cylinders
def test_a_hole_of_3_mm_5_mm_deep(robot, robot_root, tmp_path):
    before = fingerprint(robot_root)
    out = edits.apply(robot, [dict(op="cut", part="hub", shape="cylinder", frame=at(0, 0, 10), size=dict(d=3, h=5))], tmp_path / "new")
    new = Model.load(out)
    assert robot.solids["hub"].volume() - new.solids["hub"].volume() == pytest.approx(35.3, abs=0.5)
    assert new.solids["hub"].winding_number([[0, 0, 5.1], [0, 0, 4.9], [1.4, 0, 9]]) == [0, 1, 0]                 # it goes down from the face, 5 mm and no more
    whole(out, "hub")
    assert fingerprint(robot_root) == before
    assert {n for n in new.parts if new.parts[n].sha != robot.parts[n].sha} == {"hub"}
    row = next(p for p in json.loads((out / "manifest.json").read_text(encoding="utf-8"))["parts"] if p["name"] == "hub")
    assert row["volume_mm3"] == pytest.approx(new.solids["hub"].volume(), abs=0.06) and row["triangles"] == new.solids["hub"].num_tri()


def test_a_box_that_is_added_stands_on_the_face(robot, tmp_path):
    new = Model.load(edits.apply(robot, [dict(op="add", part="hub", shape="box", frame=at(0, 0, 10), size=dict(x=4, y=5, z=3))], tmp_path / "new"))
    assert new.solids["hub"].volume() - robot.solids["hub"].volume() == pytest.approx(60, abs=0.01)
    assert new.solids["hub"].bounding_box()[5] == pytest.approx(13)


def test_an_edit_that_parts_a_part_in_two_is_refused_and_says_so(robot, tmp_path):
    text = refused(robot, tmp_path, dict(op="cut", part="leg", shape="box", frame=at(35, 0, -20), size=dict(x=2, y=30, z=30)))
    assert "2 khối rời" in text and "leg" in text


def test_a_piece_in_the_air_is_refused(robot, tmp_path):
    assert "không dính" in refused(robot, tmp_path, dict(op="add", part="hub", shape="box", frame=at(0, 0, 15), size=dict(x=4, y=5, z=3)))


@pytest.mark.parametrize("e", [dict(op="cut", frame=at(0, 0, 30)), dict(op="add", frame=at(0, 0, 6))])
def test_an_edit_that_changes_nothing_is_refused(robot, tmp_path, e):
    assert "không" in refused(robot, tmp_path, dict(part="hub", shape="cylinder", size=dict(d=3, h=3), **e))


@pytest.mark.parametrize("change", [dict(part="nope"), dict(part="R_leg"), dict(shape="nope"), dict(op="move"), dict(size=dict(d=math.nan)), dict(size=dict(d=-3)), dict(size=dict(q=3)), dict(size=dict(d="3")), dict(size=[3]), dict(frame=[[1]]),
                                    dict(frame=np.diag([-1.0, 1, 1, 1]).tolist()), dict(frame=np.diag([2.0, 2, 2, 1]).tolist()), dict(frame=np.full((4, 4), math.nan).tolist())])
def test_wrong_input_is_refused(robot, tmp_path, change):
    refused(robot, tmp_path, {**dict(op="cut", part="hub", shape="cylinder", frame=at(0, 0, 10), size=dict(d=3, h=5)), **change})


def test_a_thin_wall_is_told(robot):
    cut = lambda deep: edits.plan(robot, [dict(op="cut", part="hub", shape="cylinder", frame=at(0, 0, 10), size=dict(d=3, h=deep))])
    assert any("0,40 mm" in t for t in cut(9.6).warnings)
    assert not cut(5).warnings


@pytest.fixture(scope="module")
def slab(tmp_path_factory):
    """The robot with a hub that is a plate of 1 mm"""
    return Model.load(robot_folder(tmp_path_factory.mktemp("slab") / "out", hub=mf.Manifold.cube((40, 20, 1)).translate((-20, -10, 9))))


def told(model, *es):
    return [t for t in edits.plan(model, [dict(op="cut", part="hub", **e) if "op" not in e else dict(part="hub", **e) for e in es]).warnings if "mm" in t]


@pytest.mark.parametrize("size, left", [(dict(x=8, y=8, z=0.45), "0,55"), (dict(x=8, y=8, z=0.59), "0,41"), (dict(d=3, h=0.59), "0,41"), (dict(d=3, h=0.65), "0,35")])
def test_a_thin_floor_is_told_however_shallow_the_cut(slab, size, left):
    """Everything within 0.6 mm of the face was left out, the floor of the cut too."""
    assert any(f"{left} mm" in t for t in told(slab, dict(shape="box" if "x" in size else "cylinder", frame=at(0, 0, 10), size=size)))


def test_a_floor_of_the_limit_is_not_told(slab):
    assert told(slab, dict(shape="cylinder", frame=at(0, 0, 10), size=dict(d=3, h=0.39))) == []


def test_two_pockets_that_leave_little_between_them(slab):
    assert any("0,40 mm" in t for t in told(slab, dict(shape="box", frame=at(0, 0, 10), size=dict(x=5, y=5, z=0.3)), dict(shape="box", frame=at(0, 0, 9, DOWN), size=dict(x=5, y=5, z=0.3))))


@pytest.mark.parametrize("deep", [0.5, 0.6, 2])
def test_a_thin_side_wall_is_told_however_shallow_the_hole(robot, deep):
    assert any("0,20 mm" in t for t in told(robot, dict(shape="cylinder", frame=at(0, 8.3, 10), size=dict(d=3, h=deep))))


@pytest.mark.parametrize("shape, size, frame, thick", [("box", dict(x=0.4, y=4, z=4), (0, 0, 10), "0,40"), ("box", dict(x=4, y=8, z=0.2), (0, 10, 10), "0,50"), ("cylinder", dict(d=0.5, h=3), (0, 0, 10), "0,50")])
def test_a_thin_added_piece_is_told_with_its_thickness(robot, shape, size, frame, thick):
    """The slab stands out over the edge; it reaches 0.3 mm below the face, so it is 0.5 mm thick there."""
    assert any(f"{thick} mm" in t for t in told(robot, dict(op="add", shape=shape, frame=at(*frame), size=size)))


def test_a_hole_in_a_round_bar_has_no_thin_wall(tmp_path):
    """The edge every hole has on a round face is no wall."""
    m = Model.load(robot_folder(tmp_path / "out", hub=mf.Manifold.cylinder(20, 5, 5, 96).rotate((90, 0, 0)).translate((0, 10, 5))))
    assert told(m, dict(shape="cylinder", frame=at(0, 0, 10), size=dict(d=3, h=4))) == []


def test_a_hole_that_breaks_through_leaves_a_sharp_edge_and_that_is_what_is_told(robot):
    t, = told(robot, dict(shape="cylinder", frame=at(0, 8.6, 10), size=dict(d=3, h=3)))
    assert "mép nhọn" in t and "Bàn in" in t


def test_a_version_of_a_module_is_not_written_into_that_module(robot, robot_root, tmp_path):
    """The open folder is a version elsewhere, the target lies in the module it came from."""
    before = fingerprint(robot_root)
    new = Model.load(edits.apply(robot, [dict(op="cut", part="hub", shape="cylinder", frame=at(0, 0, 10), size=dict(d=3, h=5))], tmp_path / "v/out"))
    for out in (robot_root / "new", robot_root / "stl/new", robot_root.parent / "new"):
        with pytest.raises(ValueError, match="only read"):
            edits.apply(new, [dict(op="cut", part="hub", shape="cylinder", frame=at(8, 0, 0, DOWN), size=dict(d=3, h=3))], out)
    assert fingerprint(robot_root) == before


def test_the_new_folder_is_never_in_the_source(robot, robot_root):
    before = fingerprint(robot_root)
    for out in (robot_root, robot_root / "new", robot_root / "stl", robot_root.parent):
        with pytest.raises(ValueError):
            edits.apply(robot, [dict(op="cut", part="hub", shape="cylinder", frame=at(0, 0, 10), size=dict(d=3, h=5))], out)
    assert fingerprint(robot_root) == before


def test_a_source_that_changed_since_it_was_opened_is_refused(tmp_path):
    root = robot_folder(tmp_path / "src")
    m = Model.load(root)
    write_stl(root / "stl/cap.stl", triangles(mf.Manifold.cube((20, 20, 9)).translate((25, -10, -20))))
    assert "cap" in refused(m, tmp_path, dict(op="cut", part="hub", shape="cylinder", frame=at(0, 0, 10), size=dict(d=3, h=5)))


def test_paint_areas_stay(tmp_path):
    """The attribute bytes of an STL triangle are its paint area: they must not be lost or mixed up. New faces get the first area."""
    root = robot_folder(tmp_path / "src")
    f = root / "stl/hub.stl"
    a = np.frombuffer(f.read_bytes(), _STL, offset=84).copy()
    a["a"] = np.where((a["v"][:, :, 2] == 0).all(1), 2, 1)                                                           # bottom: area 2, everything else: area 1
    f.write_bytes(f.read_bytes()[:84] + a.tobytes())
    out = edits.apply(Model.load(root), [dict(op="cut", part="hub", shape="cylinder", frame=at(0, 0, 10), size=dict(d=4, h=5))], tmp_path / "new")
    b = np.frombuffer((out / "stl/hub.stl").read_bytes(), _STL, offset=84)
    area = np.bincount(b["a"], np.linalg.norm(np.cross(b["v"][:, 1] - b["v"][:, 0], b["v"][:, 2] - b["v"][:, 0]), axis=1) / 2)
    assert area == pytest.approx([math.pi * 4 * 5 + math.pi * 4, 800 + 2 * 60 * 10 - math.pi * 4, 800], rel=2e-3)


# ------------------------------------------------------------------ connectors
def test_a_split_peg_between_two_parts(robot, robot_root, tmp_path):
    before = fingerprint(robot_root)
    P = edits.plan(robot, [PEG])
    assert 0 < P.strain <= 4 and any("bắt" in t for t in P.notes) and not P.press
    out = edits.apply(robot, [PEG], tmp_path / "new")
    new = Model.load(out)
    whole(out, "leg", "cap")
    v, w = volumes(robot), volumes(new)
    j = split_peg(np.eye(4))
    beyond = lambda g: g.trim_by_plane((0, 0, 1), 0).volume()                                                         # what lies on the other side of the face
    assert w["leg"] - v["leg"] == pytest.approx(beyond(j.plug), abs=0.01) and v["cap"] - w["cap"] == pytest.approx(beyond(j.socket_cut), abs=0.01)
    assert new.solids["leg"].bounding_box()[5] == pytest.approx(-14) and (new.solids["leg"] ^ new.solids["cap"]).volume() < 1e-3
    assert w["R_leg"] == pytest.approx(w["leg"]) and new.solids["R_leg"].bounding_box()[5] == pytest.approx(-14)
    assert fingerprint(robot_root) == before


def test_cut_puts_the_hole_in_the_part_that_was_clicked(robot, tmp_path):
    new = Model.load(edits.apply(robot, [{**PEG, "op": "cut"}], tmp_path / "new"))                                    # the peg stands on the cap and points down into the leg
    v, w = volumes(robot), volumes(new)
    assert w["leg"] < v["leg"] - 40 and w["cap"] > v["cap"] + 20 and new.solids["cap"].bounding_box()[2] == pytest.approx(-26)


def test_a_connector_that_fails_its_proof_is_refused(robot, tmp_path):
    text = refused(robot, tmp_path, {**PEG, "size": dict(d=6, length=3, catch=0.3)})
    assert "giãn" in text and "4" in text and "mảnh thật" not in text                                                 # refused before the real parts are looked at


def test_a_connector_must_hold_in_the_real_part_too(robot, tmp_path):
    """foil is 1.5 mm thick: the lobes of a 6 mm peg lie far behind it, so the peg slides although the library calls it good."""
    e = {**PEG, "frame": at(35, 0, -40, DOWN), "other_part": "foil"}
    assert "mảnh thật" in refused(robot, tmp_path, e)
    assert any(re.search(r"chỉ \d+% chỗ khoét", t) for t in edits.plan(robot, [{**e, "shape": "press_peg"}]).warnings)      # ribs may hold, but the share that is in the foil is told


def test_a_connector_at_the_edge_is_refused(robot, tmp_path):
    refused(robot, tmp_path, {**PEG, "frame": at(26, 0, -20)})                                                        # the hole is open to the side
    assert "thành" in refused(robot, tmp_path, {**PEG, "frame": at(27, 0, -20)})                                      # 27 - 1.62 - 25 leaves 0.4 mm


def test_a_second_peg_in_the_same_place_is_refused(robot, tmp_path):
    assert "đâm vào chính mảnh" in refused(robot, tmp_path, PEG, PEG)


def test_what_the_new_shape_runs_into_is_told(robot):
    P = edits.plan(robot, [dict(op="add", part="hub", shape="box", frame=at(5, 0, 10), size=dict(x=4, y=5, z=3))])
    assert [t for t in P.warnings if "plate" in t and "45,00" in t] and [t for t in P.warnings if "R_plate" in t] == []        # x 3 to 7 of the new box, plate from 4 on: 3 x 5 x 3 mm


def test_a_bought_part_is_named(robot):
    m = Model(robot.root, robot.cache, {**robot.parts, "cap": dataclasses.replace(robot.parts["cap"], what="bought: Feetech STS3032")}, robot.solids, robot.kin, robot.order, robot.missing)
    assert any("mua sẵn" in t for t in edits.plan(m, [PEG]).warnings) and not any("mua sẵn" in t for t in edits.plan(robot, [PEG]).warnings)


def test_a_connector_where_the_other_part_is_not(robot, tmp_path):
    assert "foil" in refused(robot, tmp_path, {**PEG, "other_part": "foil"})


def test_a_connector_across_a_joint_is_refused(robot, tmp_path):
    assert "khớp" in refused(robot, tmp_path, {**PEG, "part": "hub", "frame": at(0, 0, 10), "other_part": "cap"})


@pytest.mark.parametrize("other", [None, "leg", "nope"])
def test_a_connector_needs_another_part(robot, tmp_path, other):
    refused(robot, tmp_path, {**PEG, "other_part": other})


def test_a_part_in_the_middle_gets_both_sides(robot, tmp_path):
    """plate exists left and right, hub once: with one hole only, the peg of the right plate would stand in solid material."""
    e = dict(op="add", part="plate", shape="split_peg", frame=at(10, 0, 10, DOWN), size={}, other_part="hub")
    [hole] = [g for n, _, g in edits.plan(robot, [e]).tools if n == "hub"]
    assert hole.bounding_box()[0] < -10 and hole.bounding_box()[3] > 10                                               # both are shown before
    out = edits.apply(robot, [e], tmp_path / "new")
    new = Model.load(out)
    whole(out, "plate", "hub")
    assert new.solids["hub"].winding_number([[10, 0, 8], [-10, 0, 8], [0, 0, 8]]) == [0, 0, 1]
    assert not [c for c in checks.static(Engine(new, 1)) if c["state"] != "small"]
    e = dict(op="cut", part="plate", shape="split_peg", frame=at(10, 0, 10, DOWN), size={}, other_part="hub")         # the other way round: a peg for each side
    assert Model.load(edits.apply(robot, [e], tmp_path / "two")).solids["hub"].winding_number([[11, 0, 13], [-11, 0, 13]]) == [1, 1]


def test_a_press_peg_says_friction_only_and_declares_only_its_own_overlap(tmp_path):
    """leg and cap already overlap by 20 x 20 x 0.01 = 4 mm3 beside the new peg. That is not the work of the edit, so the check must go on naming it."""
    e = {**PEG, "shape": "press_peg"}
    clean = Model.load(robot_folder(tmp_path / "clean"))
    P = edits.plan(clean, [e])
    assert any("ma sát" in t for t in P.warnings)
    [(a, b, mm3)] = P.press
    assert {a, b} == {"leg", "cap"} and 0.02 < mm3 < 1
    new = Model.load(edits.apply(clean, [e], tmp_path / "a"))
    assert [c["state"] for c in checks.static(Engine(new, 1)) if c["mm3"] > 0.05] == ["on record"] * 2                # left and right
    two = Model.load(edits.apply(new, [{**e, "frame": at(35, 6, -20)}], tmp_path / "two"))                            # a second one adds to the record of the first
    [(_, _, sum_)] = json.loads((two.root / "manifest.json").read_text(encoding="utf-8"))["press_fits"]
    assert sum_ == pytest.approx(2 * mm3, rel=0.02) and [c["state"] for c in checks.static(Engine(two, 1)) if c["mm3"] > 0.05] == ["on record"] * 2
    old = robot_folder(tmp_path / "old", cap=mf.Manifold.cube((20, 20, 10.01)).translate((25, -10, -20.01)))
    new = Model.load(edits.apply(Model.load(old), [e], tmp_path / "b"))
    assert [c["state"] for c in checks.static(Engine(new, 1)) if c["mm3"] > 0.05] == ["grown"] * 2


def test_steel_pins_become_a_part_of_their_own(robot, tmp_path):
    out = edits.apply(robot, [{**PEG, "shape": "steel_pins", "frame": at(30, 0, -20), "size": dict(spacing=10)}], tmp_path / "new")
    new = Model.load(out)
    [pins] = set(new.parts) - set(robot.parts)
    assert new.parts[pins].testable and new.parts[pins].body == "thigh" and new.parts[pins].copies == 2 and "steel" in new.parts[pins].what
    whole(out, "leg", "cap")
    assert new.solids["leg"].volume() < robot.solids["leg"].volume() and new.solids["cap"].volume() < robot.solids["cap"].volume()
    assert not [c for c in checks.static(Engine(new, 1)) if c["state"] != "small"]
    assert not checks.words(new) and any("dọc" in t for t in edits.plan(robot, [{**PEG, "shape": "steel_pins", "frame": at(30, 0, -20), "size": dict(spacing=10)}]).warnings)


def test_both_steel_pins_must_stand_in_both_parts(robot, tmp_path):
    """Leg and cap end at x = 45. The thin pin at 47 is in the air: the two parts could turn about the thick one."""
    e = {**PEG, "shape": "steel_pins", "frame": at(30, 0, -20)}
    assert "0% trong leg" in refused(robot, tmp_path, {**e, "size": dict(spacing=17)})
    short = Model.load(robot_folder(tmp_path / "src", cap=mf.Manifold.cube((10, 20, 10)).translate((25, -10, -20))))
    assert "0%" in refused(short, tmp_path, {**e, "size": dict(spacing=10)})


@pytest.mark.parametrize("shape", [s for s in edits.SHAPES if s not in ("box", "cylinder", "steel_pins", "servo_tray")])
def test_every_connector_can_be_set(robot, tmp_path, shape):
    e = {**PEG, "shape": shape}
    if shape == "snap_finger":
        e["size"] = dict(length=6, thick=1.2)
    out = edits.apply(robot, [e], tmp_path / "new")
    whole(out, "leg", "cap")


def test_a_tray_for_a_servo_needs_one_part_only(robot, tmp_path):
    big = robot_folder(tmp_path / "src", hub=mf.Manifold.cube((60, 60, 10)).translate((-30, -30, 0)))
    e = dict(op="add", part="hub", shape="servo_tray", frame=at(-12, -5, 10), size=dict(model="SCS0009"))
    out = edits.apply(Model.load(big), [e], tmp_path / "new")
    whole(out, "hub")
    assert "chân" in refused(robot, tmp_path / "x", {**e, "frame": at(10, 0, 10)})                                   # hangs over the edge of the small hub


def test_the_build_order_is_marked_and_the_check_says_so(robot, tmp_path):
    new = Model.load(edits.apply(robot, [PEG], tmp_path / "new"))
    assert new.order["not_updated_for"] == ["cap", "leg"] and [s["step"] for s in new.order["order"]] == [s["step"] for s in robot.order["order"]]
    assert any("not updated" in t and "leg" in t for t in checks.assembly(Engine(new, 1))["not_tested"])
    assert new.kin == robot.kin


# ------------------------------------------------------------------ the page
@pytest.fixture
def page(serve, robot_root, tmp_path, monkeypatch):
    monkeypatch.setattr(api_params, "BUILDS", tmp_path / "builds")
    s = serve(robot_root, fresh=True)
    s.sha = lambda n: s.app.model.parts[n.removeprefix("R_")].sha
    return s


def click(page, solid, point, normal, q=None, **more):
    return {**dict(q=q or {}, solid=solid, sha=page.sha(solid), point=list(point), normal=list(normal), op="cut", shape="cylinder", size=dict(d=3, h=5)), **more}


def builds():
    return sorted(api_params.BUILDS.glob("*")) if api_params.BUILDS.exists() else []


def test_the_preview_writes_nothing(page, robot_root):
    before = fingerprint(robot_root)
    r = page.post("/api/edits/preview", click(page, "leg", (35, 0, -20), (0, 0, 1), op="add", shape="split_peg", size={}))
    assert r["ok"] and r["other"] == "cap" and 0 < r["strain_percent"] <= 4 and r["notes"]                            # the part behind the face is found by itself
    assert {(t["part"], t["kind"]) for t in r["tools"]} == {("leg", "add"), ("cap", "cut")} and all(len(t["vertices"]) > 8 and len(t["triangles"]) > 8 for t in r["tools"])
    assert not builds() and fingerprint(robot_root) == before and page.app.folder == robot_root.resolve()


def test_a_refused_preview_still_shows_where(page):
    r = page.post("/api/edits/preview", click(page, "leg", (35, 0, -20), (0, 0, 1), shape="box", size=dict(x=2, y=30, z=30)))
    assert not r["ok"] and "2 khối rời" in r["refused"] and r["tools"]
    page.post("/api/edits/apply", click(page, "leg", (35, 0, -20), (0, 0, 1), shape="box", size=dict(x=2, y=30, z=30)), 422)
    assert not builds()


def test_apply_makes_a_version_with_a_report_and_undo_goes_back(page, robot_root):
    before, first = fingerprint(robot_root), page.get("/api/model")["hashes"]
    r = page.post("/api/edits/apply", click(page, "hub", (0, 0, 10), (0, 0, 1)))
    folder = api_params.BUILDS / r["version"]
    assert page.app.folder == (folder / "out").resolve() and api_params.own(folder) and r["report"]["level"] == "quick"
    assert any("chưa cập nhật" in t for t in r["report"]["not_tested"])
    second = page.get("/api/model")["hashes"]
    assert second["hub"] != first["hub"]
    page.post("/api/edits/apply", click(page, "leg", (35, 0, -20), (0, 0, 1), op="add", shape="split_peg", size={}))
    s = page.get("/api/edits")
    assert len(s["edits"]) == 2 and s["version"] and s["report"]["parts"] == 5
    page.post("/api/edits/undo")
    assert page.get("/api/model")["hashes"] == second
    page.post("/api/edits/undo")
    assert page.get("/api/model")["hashes"] == first and page.app.folder == robot_root.resolve() and page.get("/api/edits")["version"] is None
    page.post("/api/edits/undo", status=409)
    assert fingerprint(robot_root) == before


def test_what_the_preview_warned_of_stays_with_the_version(page):
    """The report of the check knows nothing of walls: after "Áp dụng" it said that all is well."""
    e = click(page, "hub", (0, 0, 10), (0, 0, 1), size=dict(d=3, h=9.6))
    warned = page.post("/api/edits/preview", e)["warnings"]
    assert any("0,40 mm" in t for t in warned)
    page.post("/api/edits/apply", e)
    page.post("/api/edits/apply", click(page, "hub", (8, 0, 0), (0, 0, -1)))
    assert [x["warnings"] for x in page.get("/api/edits")["edits"]] == [warned, []]


def test_a_version_that_is_being_made_is_safe_from_the_cleanup_of_another_process(page, monkeypatch):
    real, kept = edits.apply, []

    def slow(m, es, out):
        r = real(m, es, out)
        with monkeypatch.context() as x:                     # meanwhile another process needs room
            x.setattr(api_params, "LIMIT", 0)
            api_params.make_room(0, cache=m.cache)
            x.setattr(api_params, "LIMIT", api_params.size(m.cache) - 1)
            api_params.make_room(0, cache=m.cache)
        kept.append((out / "manifest.json").is_file())
        return r
    monkeypatch.setattr(edits, "apply", slow)
    page.post("/api/edits/apply", click(page, "hub", (0, 0, 10), (0, 0, 1)))
    assert kept == [True]


def test_undo_when_the_version_before_was_cleaned_up(page):
    page.post("/api/edits/apply", click(page, "hub", (0, 0, 10), (0, 0, 1)))
    page.post("/api/edits/apply", click(page, "hub", (8, 0, 0), (0, 0, -1)))
    api_params.remove(builds()[0])
    now = page.app.folder
    assert "không còn" in page.post("/api/edits/undo", status=409)["error"] and page.app.folder == now


@pytest.mark.parametrize("solid,deg", [("leg", 0), ("R_leg", 0), ("leg", 40), ("R_leg", 40), ("R_leg", -25)])
def test_a_click_on_the_right_or_on_a_moved_pose_lands_on_the_saved_left_part(page, robot, solid, deg):
    q = {f"{'R' if solid[0] == 'R' else 'L'}.swing": deg}
    T = Mechanism(robot.kin).pose(q)[robot.body_of(solid)]
    side = -1 if solid[0] == "R" else 1
    p, n = T @ [side * 41, 3, -20, 1], T[:3, :3] @ [0, 0, 1]                                                          # saved left place: 41, 3 on the top of the leg
    page.post("/api/edits/apply", click(page, solid, p[:3].tolist(), n.tolist(), q, shift=[0, 0]))
    m = page.app.model
    assert m.solids["leg"].winding_number([[41, 3, -22], [41, -3, -22], [29, 3, -22]]) == [0, 1, 1]
    assert m.solids["R_leg"].winding_number([[-41, 3, -22], [-41, -3, -22]]) == [0, 1]


def test_shift_and_angle_move_the_tool_in_the_face(page):
    page.post("/api/edits/apply", click(page, "hub", (0, 0, 10), (0, 0, 1), shape="box", size=dict(x=8, y=1, z=3), shift=[5, 2], angle=90))
    assert page.app.model.solids["hub"].winding_number([[5, 5, 9], [8, 2, 9], [0, 0, 9]]) == [0, 1, 1]


def test_a_connector_on_the_right_finds_the_right_neighbour(page):
    r = page.post("/api/edits/preview", click(page, "R_leg", (-35, 0, -20), (0, 0, 1), op="add", shape="split_peg", size={}))
    assert r["ok"] and r["other"] == "R_cap"
    r = page.post("/api/edits/preview", click(page, "R_plate", (-10, 0, 10), (0, 0, -1), op="add", shape="split_peg", size={}, other="plate"), 400)
    page.post("/api/edits/preview", click(page, "leg", (35, 0, -30), (0, 0, 1), op="add", shape="split_peg", size={}, other="R_cap"), 400)


def test_a_connector_with_nothing_in_front(page):
    r = page.post("/api/edits/preview", click(page, "hub", (0, 0, 0), (0, 0, -1), op="add", shape="split_peg", size={}))
    assert not r["ok"] and "không có mảnh nào" in r["refused"]


@pytest.mark.parametrize("change", [dict(point=[0, 0, 14]), dict(point=[0, 0]), dict(normal=[0, 0, 0]), dict(solid="nope"), dict(solid=None), dict(shape="nope"), dict(size=dict(d=0)), dict(angle="x"), dict(shift=[1]), dict(op=None), dict(q={"L.swing": "x"})])
def test_wrong_clicks(page, change):
    for path in ("preview", "apply"):
        assert page.post(f"/api/edits/{path}", {**click(page, "hub", (0, 0, 10), (0, 0, 1)), **change}, 400)["error"]
    assert not builds()


def test_a_click_on_a_shape_that_is_no_longer_open(page):
    old = click(page, "hub", (0, 0, 10), (0, 0, 1))
    page.post("/api/edits/apply", old)
    assert "đã đổi" in page.post("/api/edits/apply", old, 409)["error"]


def test_no_room_and_a_failing_check_leave_nothing(page, monkeypatch):
    now = page.app.folder
    e = click(page, "hub", (0, 0, 10), (0, 0, 1))
    with monkeypatch.context() as c:
        c.setattr(api_params, "LIMIT", 1)
        assert "MB" in page.post("/api/edits/apply", e, 507)["error"]
    with monkeypatch.context() as c:
        c.setattr(checks, "report", lambda *a, **k: 1 / 0)
        page.post("/api/edits/apply", e, 422)
    assert not builds() and page.app.folder == now


def test_sizes_cannot_be_typed_on_an_edited_version(serve, tmp_path, monkeypatch):
    """A rebuild from the sizes knows nothing of the edits and would drop them without a word."""
    monkeypatch.setattr(api_params, "BUILDS", tmp_path / "builds")
    s = serve(DEMO, fresh=True)
    s.sha = lambda n: s.app.model.parts[n].sha
    assert s.get("/api/params")["params"]
    first = s.get("/api/model")["hashes"]
    s.post("/api/edits/apply", click(s, "lid", (0, 0, float(s.app.model.solids["lid"].bounding_box()[5])), (0, 0, 1), size=dict(d=3, h=1)))
    p = s.get("/api/params")
    assert p["params"] is None and "sửa tay" in p["reason"] and p["version"]
    assert "sửa tay" in s.post("/api/build", {"params": {"height": 21}}, 409)["error"]
    mark = s.app.folder.parent / api_params.MARK                                                                     # a saved version that is opened again has a mark without the edits
    mark.write_text(json.dumps({k: v for k, v in json.loads(mark.read_text(encoding="utf-8")).items() if k != "edits"}), encoding="utf-8")
    assert "sửa tay" in s.get("/api/params")["reason"]
    s.post("/api/build/source")
    assert s.get("/api/model")["hashes"] == first
