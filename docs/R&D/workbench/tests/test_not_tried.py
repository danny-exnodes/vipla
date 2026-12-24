"""What no pose, way or search has tried is found now, or named in the report. Each case here was an OK without a word, or a false problem."""
import json
import runpy

import numpy as np
import pytest
from conftest import HERE
from scipy.spatial.transform import Rotation
from test_file_decides import J, X, Y, Z, around, build, met, report, said, turned
from test_order import box

from wb import checks, order, vi
from wb.kin import Mechanism
from wb.pairs import Engine

ROOT = ("base", 1, box((-10, -10, -40), (10, 10, -30)), "resin")


def go(what, parts, way, **more):
    return dict(step=what, parts=parts, way_out_world=[round(float(v), 6) for v in way], **more)


def about(axis, deg, v):
    return Rotation.from_rotvec(np.radians(deg) * np.array(axis, float)).apply(np.array(v, float))


# ------------------------------------------------------------------ the pose of a step
WAIST = dict(waist_yaw=J("base", "chest", (0, 0, 0), Z)), dict(waist_yaw=(-60, 60))
SHOULDER, KNOB = box((-26, -5, 5), (-20.2, 5, 12)), box((3, 0, 12), (8, 3, 16))                       # the knob makes the chest another obstacle for the right side than for the left one
RAILS = [box((x, y, 4), (x + 9, y + 2.9, 13)) for x in (-26, 17) for y in (-8, 5.1)]                      # leave only the way along x of the chest


@pytest.mark.parametrize("yaw", [0, 40, -25])
def test_the_way_of_the_right_part_is_mirrored_in_the_turned_body(tmp_path, yaw):
    """Mirrored at the world plane x = 0 instead, the right shoulder left the turned chest askew and ran 106 mm3 into its rails: a sound step was called a snag."""
    chest = sum(RAILS, box((-20, -5, 5), (20, 5, 12)) + KNOB)
    m = build(tmp_path / "m", dict(base=ROOT, chest=("chest", 1, chest, "resin"), shoulder=("chest", 2, SHOULDER, "resin")), *WAIST, [go("shoulder", ["shoulder"], about(Z, yaw, (-1, 0, 0)), pose_deg=dict(waist_yaw=yaw))])
    r = order.replay(m)[0]
    assert r["ok"] and r["worst_mm3"] < 0.05


@pytest.mark.parametrize("path", [False, True], ids=["straight", "path"])
def test_what_stands_in_the_true_way_of_the_right_part_is_found(tmp_path, path):
    """The post stands on the base, alike to both sides, but not to both sides of the turned chest: the left shoulder passes, the right one runs into a post."""
    at, S = about(Z, 40, (45, 0, 8)), np.array((-1, 1, 1))
    posts = around(at, 3) + around(at * S, 3)
    way = about(Z, 40, (-1, 0, 0))
    true = max((SHOULDER.mirror((1, 0, 0)).translate((d, 0, 0)).rotate((0, 0, 40)) ^ posts).volume() for d in np.arange(0, 40, 0.4))
    s = go("shoulder", ["shoulder"], way, pose_deg=dict(waist_yaw=40))
    if path:
        s["path"] = [np.block([[np.eye(3), (way * d)[:, None]], [np.zeros(3), 1]]).tolist() for d in (0, 60)]
    m = build(tmp_path / "m", dict(base=ROOT, chest=("chest", 1, box((-20, -5, 5), (20, 5, 12)), "resin"), shoulder=("chest", 2, SHOULDER, "resin"), post=("base", 1, posts, "resin")), *WAIST, [s])
    r = order.replay(m)[0]
    assert r["ok"] is False and r["between"] == ["R_shoulder", "post"] and r["worst_mm3"] == pytest.approx(true, rel=0.02) and true > 100


def test_a_pose_that_names_the_left_side_is_mirrored_too(tmp_path):
    """L.elbow in the file is R.elbow for the right copy: with a straight right arm the clip passed by the wall, which stands only on the right."""
    E, way = (-30, 0, 60), about(X, 90, Y)
    arm = dict(base=("base", 1, box((-10, -10, 50), (10, 10, 70)) + KNOB, "resin"), upper=("base", 2, box((-33, -3, 62), (-27, 3, 90)), "resin"), fore=("fore", 2, box((-33, -3, 30), (-27, 3, 58)), "resin"),
               clip=("fore", 2, box((-33, 3.1, 40), (-27, 6, 50)), "resin"), wall=("base", 1, box((26, 8, 95), (34, 30, 99)), "resin"))
    m = build(tmp_path / "m", arm, dict(elbow=J("base", "fore", E, X)), dict(elbow=(-90, 90)), [go("clip", ["clip"], way, pose_deg={"L.elbow": 90})])
    r = order.replay(m)[0]
    assert r["ok"] is False and r["between"] == ["R_clip", "wall"]


LEVER = dict(base=ROOT, lever=("arm", 1, box((5, -1, -1), (30, 1, 1)), "resin"), clip=("arm", 1, box((30.2, -1, -1), (33, 1, 1)), "resin"))
SWING = dict(a=J("base", "arm", (0, 0, 0), Z))


@pytest.mark.parametrize("limits,more", [((0, 80), {}), ((0, 110), dict(avoid=[dict(pose=dict(a=[90, 105]))])), ((0, 7 * 16), {})], ids=["beyond the range", "forbidden by avoid", "between two tried angles"])
def test_the_pose_of_a_step_is_tried_with_what_stands_there(tmp_path, limits, more):
    """The build goes through this pose for certain. The lever stood in the post there, and only what the step moves was looked at."""
    post = ("base", 1, around(about(Z, 98, (27, 0, 0)), 1), "resin")
    steps = [go("clip", ["clip"], about(Z, 98, (1, 0, 0)), pose_deg=dict(a=98)), go("post", ["post"], Z)]
    for first in (False, True):                              # the post that is mounted later is not there yet
        m = build(tmp_path / f"m{first}", LEVER | dict(post=post), SWING, dict(a=limits), steps[::-1] if first else steps, **more)
        with Engine(m, 2, store=tmp_path / "store") as e:
            hits = [c for c in checks.motion(e)["contacts"] if "step" in c]
        assert (frozenset(("lever", "post")) in met(hits)) == first and not met(hits) - {frozenset(("lever", "post"))}
    r = report(m, tmp_path)
    assert not r["ok"] and said(r, "contact in motion: lever x post", "(pose of step 2 'clip')")


def test_a_pose_among_parts_that_the_step_leaves_out_is_named(tmp_path):
    post = ("base", 1, around(about(Z, 98, (27, 0, 0)), 1), "resin")
    m = build(tmp_path / "m", LEVER | dict(post=post), SWING, dict(a=(0, 80)), [go("clip", ["clip"], about(Z, 98, (1, 0, 0)), pose_deg=dict(a=98), against=["lever"])])
    r = report(m, tmp_path)
    assert not said(r, "contact in motion") and said(r, "order: step 1 'clip': its list 'against' leaves out", "which meet in the pose of the step by")


# ------------------------------------------------------------------ several new parts in one step
CAGE, BLOCK = box((0, 30, 0), (10, 40, 10)) - box((1, 31, 1), (9, 39, 9)), box((1.1, 31.1, 1.1), (8.9, 38.9, 8.9))


@pytest.mark.parametrize("small", [0, 2], ids=["fits", "4 mm of play"])
def test_a_block_in_a_closed_cage_cannot_come_in_one_step(tmp_path, small):
    """Nobody can build that. The step moved both as one piece out of the way of the others, and nobody asked how the block got in."""
    block = box((1.1 + small, 31.1 + small, 1.1 + small), (8.9 - small, 38.9 - small, 8.9 - small))
    m = build(tmp_path / "m", dict(base=ROOT, cage=("base", 1, CAGE, "resin"), block=("base", 1, block, "resin")), {}, {}, [go("both", ["cage", "block"], Y)], sides=False)
    r = report(m, tmp_path)
    assert not r["ok"] and said(r, "order: step 1 'both': brings block and cage at once, but block lies in a closed hollow of cage")


@pytest.mark.parametrize("hole,proven", [(box((2, 38, 2), (8, 41, 8)), False), (box((0.9, 38, 0.9), (9.1, 41, 9.1)), True), (box((0.9, 28, 0.9), (9.1, 32, 9.1)), True)], ids=["a window", "open behind", "open in front"])
def test_a_group_that_no_straight_way_takes_apart_is_named(tmp_path, hole, proven):
    m = build(tmp_path / "m", dict(base=ROOT, cage=("base", 1, CAGE - hole, "resin"), block=("base", 1, BLOCK, "resin")), {}, {}, [go("both", ["cage", "block"], Z)], sides=False)
    r = report(m, tmp_path)
    assert not [t for t in r["problems"] if t.startswith("order")] and bool(said(r, "step 1 'both': brings block, cage at once", "not proven")) != proven


def test_a_group_goes_together_one_after_the_other_with_its_press_fit(tmp_path):
    """A pin through two plates, pressed into one of them: first the pin has to go, then the plates come apart. A part that has a step before is not new."""
    plates = {n: ("base", 1, box((0, 30, z), (10, 40, z + 4)) - box((4, 34, z - 1), (6, 36, z + 5)), "resin") for n, z in (("low", 0), ("high", 4.1))}
    lock = box((-3, 28, -2), (13, 42, -0.1)) + box((-3, 28, 8.2), (13, 42, 10)) + box((-3, 28, -2), (-0.1, 42, 10))                       # the plates go in sideways only
    pin = box((4.1, 34.1, 0), (5.9, 35.9, 8.1)) + box((3.95, 34.1, 1), (4.1, 35.9, 3))
    parts = dict(base=ROOT, lock=("base", 1, lock - box((4, 34, 8), (6, 36, 11)), "resin"), **plates, pin=("base", 1, pin, "resin"))
    s = go("all", ["low", "high", "pin", "lock"], Z, press_fit=[["pin", "low"]])
    m = build(tmp_path / "m", parts, {}, {}, [s], sides=False, man=dict(press_fits=[["pin", "low", float((pin ^ plates["low"][2]).volume())]]))
    with Engine(m, 2, store=tmp_path / "store") as e:
        assert order.together(m, e) == []
    one = build(tmp_path / "one", dict(base=ROOT, cage=("base", 1, CAGE, "resin"), block=("base", 1, BLOCK, "resin")), {}, {}, [go("cage", ["cage"], Y), go("both", ["cage", "block"], Z)], sides=False)
    with Engine(one, 2, store=tmp_path / "store") as e:
        assert order.together(one, e) == []


# ------------------------------------------------------------------ between the angles
def test_two_joints_are_bent_together_in_steps_of_15_degrees_at_most(tmp_path):
    """neck_yaw and neck_pitch in shares of their ranges left 30 degrees between two poses: 245 mm3 at (-45, 15) were neither found nor named."""
    top, neck = np.array((0, 0, 14.)), dict(neck_yaw=J("chest", "neck", (0, 0, 0), Z), neck_pitch=J("neck", "head", (0, 0, 14), X))
    at = turned(turned((0, 54, 24), top, X, 15), np.zeros(3), Z, -45)
    parts = dict(root=("chest", 1, ROOT[2], "resin"), a=("neck", 1, box((-4, -4, 2), (4, 4, 10)), "resin"), b=("head", 1, box((-2, 10, 22), (2, 60, 26)), "resin"), post=("chest", 1, around(at, 6), "resin"))
    m = build(tmp_path / "m", parts, neck, dict(neck_yaw=(-60, 60), neck_pitch=(-20, 20)))
    r = report(m, tmp_path, "full")
    assert frozenset(("b", "post")) in met(r["motion"]["contacts"])
    assert said(r, "motion: angles between those tried in level full", "one joint alone: all 5 at most; two together, both sides alike: all 15 at most")
    quick = said(report(m, tmp_path), "motion: angles between those tried in level quick", "neck_yaw 56", "two together")
    assert quick and "neck_yaw 56" in quick[0]


def test_the_largest_step_is_the_one_a_scan_finds(tmp_path):
    """By hand: the largest square of angles without a pose, over all places in steps of 1 degree"""
    m = build(tmp_path / "m", dict(root=("root", 1, ROOT[2], "resin"), a=("a", 2, box((-33, -3, 4), (-27, 3, 36)), "resin"), b=("b", 2, box((-31, -1, 43), (-29, 1, 90)), "resin")),
              dict(swing=J("root", "a", (-30, 0, 0), X), fold=J("a", "b", (-30, 0, 40), Y)), dict(swing=(-40, 70), fold=(0, 90)))
    with Engine(m, 1, store=tmp_path / "store") as e:
        for level in ("quick", "full"):
            use = checks.poses(e.mech, level)[0]
            alone, two = checks.widest(e.mech, use)
            P = np.array([(q.get("L.swing", 0), q.get("L.fold", 0)) for q in use] + [(0, 0)])
            far = max(np.abs(P - (x, y)).max(1).min() for x in range(-40, 71) for y in range(0, 91))
            assert two["swing", "fold"] == pytest.approx(2 * far, abs=3) and (two["swing", "fold"] <= 15 or level == "quick")
            assert alone["swing"] == max(np.diff(sorted({q.get("L.swing", 0) for q in use if set(q) <= {"L.swing"}} | {0})))


def test_the_grid_of_two_joints_keeps_to_the_rules_of_the_module(tmp_path):
    kin = json.loads((HERE.parents[3] / "env/cache/workbench/reference/lower-body-2026-12-23-1851/out/kinematics.json").read_text(encoding="utf-8"))
    mech = Mechanism(kin)
    use, _ = checks.poses(mech, "full")
    assert not [q for q in use if checks.forbidden(kin, q)] and max(checks.widest(mech, use)[1].values()) <= 15


def test_angles_that_the_module_forbids_are_not_told_as_missed(tmp_path):
    """The line said that the arm twist was tried in steps of 15 degrees; between them lay a box of 'avoid', which has a line of its own."""
    for avoid in ([], [dict(pose=dict(a=[21, 59]))]):
        m = build(tmp_path / f"m{len(avoid)}", {n: LEVER[n] for n in ("base", "lever")}, SWING, dict(a=(0, 80)), avoid=avoid)
        with Engine(m, 1, store=tmp_path / "store") as e:
            assert checks.widest(e.mech, checks.poses(e.mech, "full")[0]) == ({"a": 5}, {})


# ------------------------------------------------------------------ one line each
def test_a_range_without_the_straight_pose_and_the_gaps_are_named(tmp_path):
    parts = {n: LEVER[n] for n in ("base", "lever")}
    r = report(build(tmp_path / "m", parts, SWING, dict(a=(20, 80))), tmp_path)
    assert said(r, "motion: the straight pose lies outside the range of a 20 to 80;") and said(r, "gaps: how near moving parts come to each other was measured only in the straight pose")
    r = report(build(tmp_path / "n", parts, SWING, dict(a=(-20, 80))), tmp_path)
    assert not said(r, "straight pose lies outside")


@pytest.mark.parametrize("axis,handle,named", [(Z, False, True), (X, False, False), (Z, True, False)], ids=["two doors", "about the axis from left to right", "one piece"])
def test_right_copies_that_turn_with_the_left_ones_are_named(tmp_path, axis, handle, named):
    parts = dict(base=ROOT, door=("door", 2, box((-30, -1, 0), (-1, 1, 20)), "resin")) | (dict(handle=("door", 1, box((-0.9, -1, 0), (0.9, 1, 20)), "resin")) if handle else {})
    r = report(build(tmp_path / "m", parts, dict(hatch=J("base", "door", (0, 0, 0), axis)), dict(hatch=(0, 30))), tmp_path)
    assert bool(said(r, "motion: right copies turned the same way as the left ones", "hatch: R_door")) == named


def armour(copies=2, uneven=True):
    """A shell with an undercut in the frame, which on the right side only an even frame has"""
    bay = box((-10.1, -3.2, 7.8), (-8, 3.2, 12.2)) + box((-8.1, -5.1, 7.8), (-5.8, 5.1, 12.2))
    frame = box((-10, -5, 0), (10, 5, 20)) - bay - (box((5.8, -5.1, 7.8), (10.1, 5.1, 12.2)) if uneven else bay.mirror((1, 0, 0)))
    shell = box((-14, -5, 0), (-10.2, 5, 20)) + box((-10.3, -3, 8), (-8, 3, 12)) + box((-8.1, -5, 8), (-6, 5, 12))
    return dict(frame=("base", 1, frame, "resin"), shell=("base", copies, shell, dict(what="resin", kind="shell")))


@pytest.mark.parametrize("uneven", [True, False])
def test_an_uneven_middle_part_that_stops_only_the_left_copy_is_named(tmp_path, uneven):
    """The right shell falls off, because the undercut of the frame is only on the left."""
    r = report(build(tmp_path / "m", armour(uneven=uneven), {}, {}), tmp_path)
    assert r["escape"]["holds"] == ["shell"] and bool(said(r, "escape: right copies were not searched, but what stops the left one", "shell: frame")) == uneven


@pytest.mark.parametrize("body,named", [("arm", True), ("base", False)])
def test_armour_that_only_another_body_holds_is_named(tmp_path, body, named):
    """The lever above the cover turns away, then nothing holds the cover."""
    tray = box((-10, -10, -4), (10, 10, 0)) + box((-10, -10, 0), (-8, 10, 5)) + box((8, -10, 0), (10, 10, 5)) + box((-8, -10, 0), (8, -8, 5)) + box((-8, 8, 0), (8, 10, 5))
    parts = dict(tray=("base", 1, tray, "resin"), cover=("base", 1, box((-7.9, -7.9, 0.1), (7.9, 7.9, 2)), dict(what="resin", kind="shell")), lever=(body, 1, box((-3, -20, 2.2), (3, 20, 5)) + box((-3, 20, 2.2), (3, 24, 9)), "resin"),
                 knob=("arm", 1, box((-3, 30, 2), (3, 33, 9)), "resin"))
    parts["tray"] = ("base", 1, tray - box((-3.2, -21, 2), (3.2, 21, 6)), "resin")
    r = report(build(tmp_path / "m", parts, dict(a=J("base", "arm", (0, 26, 6), X)), dict(a=(0, 30)), sides=False), tmp_path)
    assert r["escape"]["holds"] == ["cover"] and bool(said(r, "escape: held only by parts that move against them", "cover: lever")) == named


def test_keys_and_kinds_that_nobody_reads_are_named_once(tmp_path):
    parts = {n: (*LEVER[n][:3], dict(what="resin", copy=2, kind=k, change="a note of another session")) for n, k in (("base", "frame"), ("lever", "Shell"), ("clip", "armour"))}
    m = build(tmp_path / "m", parts, SWING, dict(a=dict(range=[0, 80], drive=dict(a=-1), Sign=-1)), [go("clip", ["clip"], X, agianst=["lever"], note="read by people")], carry=dict(clip="arm"), sides=False)
    r = report(m, tmp_path)
    for t in ("manifest.json: nobody reads the key 'copy' (part base, part lever, part clip); near it: 'copies'", "kinematics.json: nobody reads the key 'drive' (limits_deg of a); near it: 'drives'",
              "kinematics.json: nobody reads the key 'Sign' (limits_deg of a); near it: 'sign'", "kinematics.json: nobody reads the key 'carry'; near it: 'carried'", "build-order.json: nobody reads the key 'agianst' (step 1); near it: 'against'",
              "manifest.json: kind 'Shell' (lever) is not known, only 'shell' counts as armour; near it: 'shell'", "manifest.json: kind 'armour' (clip) is not known, only 'shell' counts as armour"):
        assert r["not_tested"].count(t) == 1, t
    assert len(said(r, "nobody reads")) == 5


def test_the_files_of_this_repository_have_no_unknown_key(module_files):
    assert module_files == []


@pytest.fixture
def module_files():
    from types import SimpleNamespace

    from wb import keys
    read, out = lambda f: json.loads(f.read_text(encoding="utf-8")) if f.exists() else None, []
    for f in (HERE.parents[2] / "R&D").glob("*/out/manifest.json"):
        parts = {p["name"]: SimpleNamespace(kind=p.get("kind", "")) for p in read(f)["parts"]}
        out += keys.strange(SimpleNamespace(root=f.parent, kin=read(f.with_name("kinematics.json")), order=read(f.with_name("build-order.json")), parts=parts))
    return out


# ------------------------------------------------------------------ the verdict
def test_an_ok_with_ways_through_parts_that_were_left_out_says_so(tmp_path, capsys):
    """The step may be done on the bench, so it is no problem, but the last line said OK and nothing else."""
    wall = ("base", 1, box((-40, -5, 5), (-35, 5, 12)), "resin")
    parts = dict(base=ROOT, chest=("base", 1, box((-20, -5, 5), (20, 5, 12)), "resin"), wall=wall, shoulder=("base", 2, SHOULDER, "resin"), cage=("base", 1, CAGE, "resin"), ball=("base", 1, BLOCK, dict(what="resin", kind="shell")))
    show = runpy.run_path(str(HERE.parent / "wb.py"))["show"]
    r = report(build(tmp_path / "m", parts, {}, {}, [go("shoulder", ["shoulder"], (-1, 0, 0), against=["chest"])]), tmp_path)
    show(r)
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert r["ok"] and r["but"] == "1 way runs into parts left out by 'against', see NOT TESTED" and last.startswith(f"OK, but {r['but']}")
    assert vi.report(r)["but"] == "1 bước có đường lắp vướng vào mảnh mà mục against bỏ sót, xem phần Chưa kiểm tra"
    r = report(build(tmp_path / "n", {n: p for n, p in parts.items() if n != "wall"}, {}, {}, [go("shoulder", ["shoulder"], (-1, 0, 0), against=["chest"])]), tmp_path)
    show(r)
    assert r["ok"] and r["but"] == "" and capsys.readouterr().out.strip().splitlines()[-1].startswith("OK (")
