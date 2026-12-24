import importlib.util
import json
import subprocess
import sys

import numpy as np
import pytest
from conftest import FIXTURES, HERE, cube_triangles, write_stl
from wb import checks
from wb.model import Model
from wb.pairs import Engine

JOBS = 6
GRID = [{"L.knee": k, "L.hip_pitch": p} for k in (0, 45, 90) for p in (0, 45)]


@pytest.fixture(scope="module")
def engine(lower):
    with Engine(lower, JOBS) as e:
        yield e


@pytest.fixture(scope="module")
def known_overlaps(lower):
    s = json.loads((lower.root / "check.json").read_text(encoding="utf-8"))["static"]
    rows = [(a, b, v) for a, b, v, *_ in s["overlaps"] + s["press_fits"]]
    def get(both_sides=False):
        right = lambda n: "R_" + n if n in lower.parts and lower.parts[n].copies == 2 else n.removeprefix("R_")
        return {frozenset(p) for a, b, _ in rows for p in ((a, b), (right(a), right(b)))} if both_sides else rows
    return get


def new_contacts(engine, q):
    return checks.excess(engine, [q])


def module(root, parts, **files):
    """Folder of 10 mm cubes: {name: (offset, extra manifest fields)}; files: kinematics and order as dicts."""
    (root / "stl").mkdir(parents=True, exist_ok=True)
    rows = []
    for n, (at, more) in parts.items():
        write_stl(root / f"stl/{n}.stl", cube_triangles() + np.array(at, float))
        rows.append(dict(file=f"{n}.stl", name=n, link="pelvis", copies=1, what="test cube") | more)
    (root / "manifest.json").write_text(json.dumps(dict(parts=rows)), encoding="utf-8")
    for n, d in files.items():
        (root / {"kin": "kinematics.json", "order": "build-order.json"}[n]).write_text(json.dumps(d), encoding="utf-8")
    return root


@pytest.fixture
def tmp_model(tmp_path):
    """Two cubes 2 mm apart."""
    def make(what="test cube", **files):
        return Model.load(module(tmp_path / "m", {"thigh_gold": ((0, 0, 0), dict(what=what)), "bone": ((12, 0, 0), {})}, **files), tmp_path / "cache")
    return make


HINGE = dict(joints={"lid": dict(parent="pelvis", child="lid", point=[11, 0, 10], axis=[0, 1, 0])}, limits_deg={"lid": {"range": [-60, 0]}},
             bodies={"pelvis": {"parts": ["thigh_gold"]}, "lid": {"parts": ["bone"]}})


# ------------------------------------------------------------------ known results of the lower body
def test_static_matches_known_result(engine, known_overlaps):
    new = {frozenset((c.a, c.b)): c.mm3 for c in engine.pose_contacts({}) if c.mm3 > 1e-3 and "stand_plug" not in (c.a, c.b)}
    for a, b, v in known_overlaps():
        assert new[frozenset((a, b))] == pytest.approx(v, rel=0.02, abs=2e-3)
    assert len(new) == len(known_overlaps(both_sides=True))


@pytest.mark.parametrize("joint,free,hit", [("L.knee", 90, 94), ("L.hip_pitch", 45, 51), ("L.hip_pitch", -10, -14), ("L.hip_roll", 20, 26), ("L.hip_roll", -5, -12)])
def test_limits(engine, joint, free, hit):
    assert not new_contacts(engine, {joint: free}) and new_contacts(engine, {joint: hit})


def test_right_side_hits_like_the_left(engine):
    other = lambda n: n.removeprefix("R_") if n.startswith("R_") else "R_" + n if "R_" + n in engine.shape else n
    L, R = ({frozenset((c.a, c.b)): v for c, v in new_contacts(engine, {s + ".knee": 94})} for s in "LR")
    assert L and {frozenset(map(other, p)): v for p, v in L.items()} == pytest.approx(R)


def test_both_knees_need_outward_roll(engine):
    both = lambda r: {f"{s}.{j}": v for s in "LR" for j, v in (("knee", 90), ("hip_roll", r))}
    assert new_contacts(engine, both(0)) and not new_contacts(engine, both(7))


def test_same_answer_as_moving_the_solids(engine, lower):
    """Relative position, mirroring, box filter and memory together must give what the plain calculation gives."""
    q = {"L.knee": 94, "R.hip_roll": 26}
    T = engine.mech.pose(q)
    names = [n for n in lower.solids if lower.body_of(n) in ("thigh", "shin", "knee_block", "R_yoke", "R_thigh", "pelvis")]
    G = {n: lower.solids[n].transform(T[lower.body_of(n)][:3]) for n in names}
    B = {n: np.array(g.bounding_box()) for n, g in G.items()}
    plain = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if max((B[a][:3] - B[b][3:]).max(), (B[b][:3] - B[a][3:]).max()) <= 0:
                v = float((G[a] ^ G[b]).volume())
                if v > 1e-3:
                    plain[a, b] = v
    fast = {(c.a, c.b): c.mm3 for c in engine.pose_contacts(q) if c.mm3 > 1e-3 and {c.a, c.b} <= set(names)}
    assert fast.keys() == plain.keys() and all(fast[k] == pytest.approx(plain[k], rel=0.01, abs=1e-3) for k in plain)


# ------------------------------------------------------------------ memory
@pytest.fixture(scope="module")
def changed_stl(lower, tmp_path_factory):
    from wb.model import read_stl
    V, T = read_stl(lower.parts["thigh_gold"].file.read_bytes())
    f = tmp_path_factory.mktemp("changed") / "thigh_gold.stl"
    write_stl(f, V[T] + np.float32([0.02, 0, 0]))
    return f


def test_only_changed_part_is_retested(lower, changed_stl, tmp_path):
    with Engine(lower, JOBS, store=tmp_path) as e:                                       # empty memory: nothing left over from an earlier run
        first = e.sweep(GRID)
        assert e.stats["remembered"] == 0 and e.stats["tested"] > 1000
    with Engine(lower.replace("thigh_gold", changed_stl), JOBS, store=tmp_path) as e2:
        second = e2.sweep(GRID)
        assert e2.stats["remembered"] > 0.9 * (e2.stats["tested"] + e2.stats["remembered"]) and e2.stats["tested"] > 0
    other = lambda cs: [c for c in cs if "thigh_gold" not in c.a + c.b]
    assert other(first) == other(second)


def test_new_shape_never_uses_old_result(tmp_model, tmp_path):
    m = tmp_model()
    with Engine(m, JOBS, store=tmp_path) as e:
        assert e.pose_contacts({}) == []
        write_stl(m.root / "stl/thigh_gold.stl", cube_triangles() + np.array([5.0, 0, 0]))
        e.reload()
        assert [(c.a, c.b, round(c.mm3, 3)) for c in e.pose_contacts({})] == [("thigh_gold", "bone", 300)]


def test_gap(tmp_model, tmp_path):
    with Engine(tmp_model(), JOBS, store=tmp_path) as e:
        assert e.pose_contacts({}, gap=1.9) == [] == e.pose_contacts({})
        c, = e.pose_contacts({}, gap=3)
        assert c.mm3 == 0 and c.gap_mm == pytest.approx(2)


# ------------------------------------------------------------------ poses, words, report
def test_table_uses_the_larger_neighbour(lower):
    r = lambda k, p: checks.smallest_roll(lower.kin, k, p)
    assert (r(90, 0), r(90, -5), r(75, 5), r(50, -10), r(10, 0)) == (7, 13, 7, 2, None)


def test_poses(engine):
    quick, _ = checks.poses(engine.mech, "quick")
    full, left_out = checks.poses(engine.mech, "full")
    assert {"L.hip_pitch": 45, "R.hip_pitch": -10} in quick and {"L.hip_pitch": 17.5} in quick
    assert {"L.knee": 90, "L.hip_roll": 7, "R.knee": 90, "R.hip_roll": 7} in quick
    assert all(q in full for q in quick) and {"R.knee": 37} in full and {"waist_yaw": -25} in full
    assert {"L.knee": 90, "L.ankle_pitch": -18, "L.ankle_roll": 9} in full
    less = lambda q: any(q.get(s + ".hip_roll", 0) < (checks.smallest_roll(engine.mech.kin, q["L.knee"], q.get(s + ".hip_pitch", 0)) or 0) for s in "LR")
    assert {"L.knee": 90, "R.knee": 90} in left_out and all(q["L.knee"] == q["R.knee"] and less(q) for q in left_out)


def test_forbidden_words(tmp_model):
    assert checks.words(tmp_model(what="M2 screw")) == ["thigh_gold: screw, M2"]


def test_ordinary_words_pass(tmp_model, lower):
    assert checks.words(tmp_model(what="minute part, children, M-shaped, screen")) == [] == checks.words(lower)


@pytest.mark.parametrize("text,word", [("ISO 4762 M3x8", "ISO 4762"), ("hot-melt", "hot-melt"), ("hot melt stick", "hot-melt"), ("resin weld along the seam", "weld"), ("bonded to the shell", "bonded"), ("double-sided tape", "tape"),
                                       ("silicone sealant", "sealant"), ("two rivets", "rivet"), ("riveted", "rivet"), ("vít me 4 mm", "vít"), ("vit me", "vít"), ("long đen", "long đen"), ("lông đền", "long đen"), ("đinh tán", "đinh tán"), ("băng dính", "băng dính")])
def test_words_for_every_other_way_to_fasten(tmp_model, text, word):
    found = checks.words(tmp_model(what=f"plate, {text}, 2 mm"))
    assert len(found) == 1 and word in found[0]


@pytest.mark.parametrize("text", ["ribbon", "welded steel is not used here", "tapered", "tapering", "ISO 2768 tolerance", "phân tán", "seal ring", "riverside", "vitamin", "metal plate", "áo len dài", "vai trò của me"])
def test_words_that_only_look_alike_pass(tmp_model, text):
    assert checks.words(tmp_model(what=text)) == []


def test_vietnamese_words(tmp_model):
    assert checks.words(tmp_model(what="lỗ ren, dán keo", order={"order": [{"step": "bắt ốc vít"}]})) == ["thigh_gold: ren, keo, dán", "step 'bắt ốc vít': vít, ốc"]


def test_simple_hinge_module(tmp_model, tmp_path):
    with Engine(tmp_model(kin=HINGE), JOBS, store=tmp_path) as e:                        # the lid turns away from the box
        r = checks.report(e, "full")
        assert r["ok"] and r["motion"]["poses"] == 16, r                                 # every 5 deg to -60, and 1 to 4 deg next to rest
    bad = HINGE | dict(limits_deg={"lid": {"range": [0, 60]}})                           # and into it
    with Engine(tmp_model(kin=bad), JOBS, store=tmp_path) as e:
        r = checks.report(e, "quick")
        assert not r["ok"] and r["motion"]["contacts"][0]["q"]["lid"] > 0


def test_module_without_kinematics(tmp_model, tmp_path):
    with Engine(tmp_model(), JOBS, store=tmp_path) as e:
        r = checks.report(e, "quick")
    assert r["ok"] and "motion: no kinematics.json" in r["not_tested"] and "motion" not in r
    assert all(any(t.startswith(n) for t in r["not_tested"]) for n in ("escape", "order", "load"))


def test_touching_bodies_and_untestable_parts_are_named(tmp_path):
    kin = HINGE | dict(bodies={"pelvis": {"parts": ["thigh_gold", "open"]}, "lid": {"parts": ["bone"]}})
    root = module(tmp_path / "m", {"thigh_gold": ((3, 0, 0), {}), "bone": ((12, 0, 0), {}), "open": ((50, 0, 0), {})}, kin=kin)
    write_stl(root / "stl/open.stl", cube_triangles()[1:])
    with Engine(Model.load(root, tmp_path / "cache"), JOBS, store=tmp_path) as e:
        r = checks.report(e, "quick")
    assert not r["ok"] and r["touching_at_rest"] == ["thigh_gold x bone"]
    assert any("overlap at rest, not on record: thigh_gold x bone 100.0 mm3" in p for p in r["problems"])
    assert any(t.startswith("part open: not testable") for t in r["not_tested"]) and any(p.startswith("part open") for p in r["problems"])


def test_part_gone_from_the_module_and_idle_joint_are_named(tmp_model, tmp_path, engine):
    kin = HINGE | dict(bodies={"pelvis": {"parts": ["thigh_gold", "hook"]}, "lid": {"parts": ["bone"]}})
    with Engine(tmp_model(kin=kin), JOBS, store=tmp_path) as e:
        r = checks.report(e)
    assert not r["ok"] and any(p.startswith("part hook") for p in r["problems"]) and any(t.startswith("part hook") for t in r["not_tested"])
    assert "joint waist_yaw: moves no part of this module" in checks.untested(engine.model, engine.mech)


def test_faces_that_only_touch_are_named(tmp_path):
    root = module(tmp_path / "m", {"thigh_gold": ((2, 0, 0), {}), "bone": ((12, 0, 0), {})}, kin=HINGE)
    with Engine(Model.load(root, tmp_path / "cache"), JOBS, store=tmp_path) as e:
        r = checks.report(e, "quick")
    assert r["touching_at_rest"] == ["thigh_gold x bone"] and r["static"] == []


def test_press_fit_on_record_is_listed_but_no_problem(tmp_path):
    root = module(tmp_path / "m", {"a": ((0, 0, 0), {}), "b": ((9.9, 0, 0), {})})
    d = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    for mm3, ok in ((10, True), (8, False)):
        (root / "manifest.json").write_text(json.dumps(d | dict(press_fits=[["a", "b", mm3]])), encoding="utf-8")
        with Engine(Model.load(root, tmp_path / "cache"), JOBS, store=tmp_path) as e:
            r = checks.report(e)
        assert r["ok"] is ok and len(r["static"]) == 1


def test_lower_body_quick_report(engine):
    r = checks.report(engine, "quick")
    assert r["ok"], r["problems"]
    assert "roll_servo x roll_horn" in r["touching_at_rest"] and r["roll_rule"] == "both_knees_alike"
    assert any("nothing stands there yet in step 8 'front plate'" in t for t in r["not_tested"])


def test_command_line(tmp_path):
    def run(root, *more):
        return subprocess.run([sys.executable, str(HERE.parent / "wb.py"), "check", str(root), "--jobs", "2", *more], capture_output=True, text=True, encoding="utf-8", timeout=100)
    good = module(tmp_path / "good", {"a": ((0, 0, 0), {}), "b": ((12, 0, 0), {})})
    p = run(good, "--json", str(tmp_path / "r.json"))
    assert p.returncode == 0 and "chưa in thử" in p.stdout, p.stdout + p.stderr
    r = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert r["ok"] is True and "load" not in r["times"] and {"open", "servo_load", "total"} <= set(r["times"]) and "servo_load" in p.stdout      # opening the model and the load of the servos once shared one name
    assert run(module(tmp_path / "bad", {"a": ((0, 0, 0), {}), "b": ((5, 0, 0), {})})).returncode == 1
    assert run(tmp_path / "nothing").returncode == 2
    assert run(good, "--json", str(good / "r.json")).returncode == 2 and not (good / "r.json").exists()


# ------------------------------------------------------------------ demo: a plain revolute joint with a snap
def demo(tmp_path, catch):
    """Report on the demo box with another 'catch' in kinematics.json (None = not declared)."""
    from demo.build import DEFAULTS, build
    build(DEFAULTS, tmp_path / "demo")
    f = tmp_path / "demo/kinematics.json"
    kin = json.loads(f.read_text(encoding="utf-8"))
    old = kin["joints"]["lid"].pop("catch")
    if catch is not None:
        kin["joints"]["lid"]["catch"] = old | catch
    f.write_text(json.dumps(kin), encoding="utf-8")
    with Engine(Model.load(tmp_path / "demo", tmp_path / "cache"), 2, store=tmp_path) as e:
        return checks.report(e, "quick")


def test_declared_catch_is_seen_and_named(tmp_path):
    r = demo(tmp_path, {})
    b, = r["motion"]["hook_bends"]
    assert r["ok"] and b["parts"] == ["box", "lid"] and b["most_mm3"] > 0.5 and b["strain_percent"] == 1.37       # not clear: bends


@pytest.mark.parametrize("catch,text", [
    (dict(until_deg=2.0), "contact in motion: box x lid"),                               # range declared too small: the rest of the hook is a contact
    (None, "contact in motion: box x lid"),                                              # not declared at all
    (dict(parts=["lid", "hinge_cap"]), "contact in motion: box x lid"),                  # another pair is not excused
    (dict(until_deg=-4.25), "nothing catches"),
    (dict(strain_percent=4.6), "limit 4.0 %"),
    (dict(strain_percent=None), "no strain_percent")])
def test_wrong_catch_is_a_problem(tmp_path, catch, text):
    r = demo(tmp_path, catch)
    assert not r["ok"] and any(text in p for p in r["problems"]), r["problems"]


# ------------------------------------------------------------------ escape, order and load in the report
@pytest.fixture(scope="module")
def lower_report(engine):
    return checks.report(engine, "quick")


def test_friction_is_said_apart_from_holds(lower_report):
    e = lower_report["escape"]
    names = [x.split(":")[0] for x in e["no_positive_catch"]]
    assert "rear_plate" in names and "knee_cap" in names and not set(names) & set(e["holds"]) and "toe_cap" in e["holds"] and e["loose"] == []


def test_recorded_snags_are_printed(lower_report):
    s = lower_report["order"]["snags"]
    assert len(s) == 7 and sum("with the hook bent" in x for x in s) == 3 and any("gold panel" in x for x in s)
    assert any(x.startswith("thigh_gold: stopped, but") for x in lower_report["escape"]["remarks"])
    assert sum("path not in the file" in x for x in lower_report["not_tested"]) == 24


def test_servo_load_is_reported(lower_report):
    s = lower_report["load"]["servos"]
    assert set(s) >= {"L.hip_pitch", "R.knee"} and all(t["factor"] is None or t["factor"] > 1 for t in s.values()) and s["L.hip_pitch"]["servo_kgcm"] > 0.5


def test_loose_part_fails_the_report(lower):
    """The fault of the old hook: rim and shell leave only together, each one alone is stopped."""
    with Engine(lower.replace("buttock_rim", FIXTURES / "buttock_rim-loose-hook.stl"), JOBS) as e:
        x = checks.escapes(e)
    assert "loose: buttock_rim + buttock_shell can move 3 mm without bending anything" in x["problems"]


def test_replay_with_workers_gives_the_same(lower, engine):
    from wb import order
    a = order.replay(lower, engine)
    for i in (0, 5, 20, 31, 34, 121):                        # plain, hook, snag, no path, two tongues, press fit
        b = order.replay_step(lower, i)
        assert {k: v for k, v in a[i].items() if k != "path"} == {k: v for k, v in b.items() if k != "path"}


def steps(tmp_path, wall=None, **step):
    """Cube a goes up from beside cube b; with 'wall' another cube hangs over it."""
    parts = {"a": ((0, 0, 0), {}), "b": ((12, 0, 0), {})} | ({"wall": ((0, 0, wall), {})} if wall else {})
    s = dict(step="a from above", parts=["a"], way_out_world=[0, 0, 1]) | step
    with Engine(Model.load(module(tmp_path / "m", parts, order=dict(order=[s])), tmp_path / "cache"), 2, store=tmp_path) as e:
        return checks.report(e)


def test_collision_during_assembly_is_a_problem_even_if_recorded(tmp_path):
    assert not any(p.startswith("order") for p in steps(tmp_path / "1")["problems"])
    r = steps(tmp_path / "2", wall=15)
    assert not r["ok"] and any(p.startswith("order: step 1") and "between a and wall" in p for p in r["problems"])
    r = steps(tmp_path / "3", wall=15, ok=False, worst_overlap_mm3=1000)
    assert any(p.startswith("order: step 1") for p in r["problems"]) and not r["order"]["snags"]


def test_step_with_a_missing_part_or_too_much_strain_is_a_problem(tmp_path):
    assert any("moves gone" in p for p in steps(tmp_path / "1", parts=["a", "gone"])["problems"])
    assert any("5 % strain" in p for p in steps(tmp_path / "2", snap=[dict(part="a", strain_percent=5)])["problems"])


def test_part_without_any_hold_is_loose(tmp_path):
    r = steps(tmp_path)
    assert not r["ok"] and "loose: a can move 3 mm without bending anything" in r["problems"]


def test_a_step_with_nothing_standing_there_is_named(tmp_path):
    """The first part of a new module on the table: its way out is free whatever the shape."""
    up = dict(way_out_world=[0, 0, 1])
    order = dict(order=[dict(step="base", parts=["b"], **up), dict(step="a from above", parts=["a"], **up)])
    with Engine(Model.load(module(tmp_path / "m", {"a": ((0, 0, 0), {}), "b": ((12, 0, 0), {})}, order=order), tmp_path / "cache"), 2, store=tmp_path) as e:
        x = checks.assembly(e)
    assert not x["problems"] and [t for t in x["not_tested"] if "nothing stands there yet" in t] == ["order: nothing stands there yet in step 1 'base', so the way out proves nothing"]


def test_a_part_missing_in_the_list_of_a_step_is_named(tmp_path):
    """The wall of 10 x 10 x 10 mm hangs over the cube: 1000 mm3 at the place 16 mm up, one of the places 0.4 mm apart. It is told with name and volume, but the list may be right, so it is no problem
    of the module."""
    for name, at, text in (("hit", 16, "step 1 'a from above': its list 'against' leaves out wall, mounted before it by the order of the steps, and the way runs 1000.0 mm3 into it"),
                           ("free", -30, "the list 'against' of step 1 leaves out parts mounted before it by the order of the steps; tried as well, none is in the way")):
        r = steps(tmp_path / name, wall=at, against=["b"])
        assert any(text in t for t in r["not_tested"]) and not any(p.startswith("order") for p in r["problems"]), r["not_tested"]
        assert not any("leaves out" in t for t in steps(tmp_path / (name + "2"), wall=at, against=["b", "wall"])["not_tested"])


def test_overloaded_servo_is_a_problem(engine, monkeypatch):
    from wb import load
    monkeypatch.setitem(load.RATED, "STS3032", 0.5)
    assert any(p.startswith("load: servo L.hip_pitch") for p in checks.torques(engine)["problems"])


def test_changed_shape_searches_again(tmp_path):
    parts = {"a": ((0, 0, 0), {}), "b": ((12, 0, 0), {}), "far": ((90, 0, 0), {})}
    root = module(tmp_path / "m", parts, order=dict(order=[dict(step="a", parts=[n], way_out_world=[0, 0, 1]) for n in parts]))
    with Engine(Model.load(root, tmp_path / "cache"), 2, store=tmp_path) as e:
        first, again = checks.escapes(e)["searched"], checks.escapes(e)["searched"]
        write_stl(root / "stl/b.stl", cube_triangles() + np.array([12.0, 0, 1]))
        e.reload()
        assert first > 0 == again and 0 < checks.escapes(e)["searched"] < first      # 'far' is remembered


@pytest.mark.parametrize("bump,ok", [(0, True), (0.05, False)])
def test_round_seat_is_no_contact_but_a_bump_is(tmp_path, bump, ok):
    """Pin and bore of one radius, both drawn with 48 corners: turned, the corners overlap. A real rib of 0.05 mm on the pin, turning into a groove wall, must still be found."""
    import manifold3d as mf
    root = module(tmp_path / "m", {"block": ((0, 0, 0), {}), "pin": ((0, 0, 0), {})}, kin=dict(
        joints={"turn": dict(parent="pelvis", child="arm", point=[0, 0, 0], axis=[0, 0, 1])}, limits_deg={"turn": {"range": [0, 30]}}, bodies={"pelvis": {"parts": ["block"]}, "arm": {"parts": ["pin"]}}))
    round_ = lambda r, h: mf.Manifold.cylinder(h, r, r, 48)
    rib = mf.Manifold.cube((2 + bump, 1, 10)).translate((0, -.5, 0))
    pin = round_(2, 10) + rib if bump else round_(2, 10)
    for n, g in dict(block=mf.Manifold.cube((10, 10, 10)).translate((-5, -5, 0)) - pin, pin=pin).items():
        q = g.to_mesh()
        write_stl(root / f"stl/{n}.stl", np.asarray(q.vert_properties)[:, :3][np.asarray(q.tri_verts)])
    with Engine(Model.load(root, tmp_path / "cache"), 2, store=tmp_path) as e:
        mo = checks.motion(e)
    assert (mo["contacts"] == []) is ok and bool(mo["round_seats"]) is ok, mo


# ------------------------------------------------------------------ files that would switch a test off
def lid_step(**more):
    return dict(order=[dict(step="bone on", parts=["bone"], path=[np.eye(4).tolist(), [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 40], [0, 0, 0, 1]]], **more)])


def quick(root, tmp_path):
    with Engine(Model.load(root, tmp_path / "cache"), 1, store=tmp_path / "s") as e:
        return checks.report(e, "quick")


def test_a_mounted_part_in_parts_not_placed_is_a_problem(tmp_path):
    """Named there, a part was left out of the overlaps at rest, the search and the load without a word."""
    cubes = {"box": ((0, 0, 0), {}), "bone": ((5, 0, 0), {})}
    r = quick(module(tmp_path / "m", cubes, order=lid_step() | dict(parts_not_placed=["bone"])), tmp_path)
    assert any(p.startswith("overlap at rest, not on record: box x bone") or p.startswith("overlap at rest, not on record: bone x box") for p in r["problems"]) and any("parts_not_placed names bone, but step 1 mounts it" in p for p in r["problems"])
    r = quick(module(tmp_path / "n", cubes | {"plug": ((30, 0, 0), {})}, order=lid_step(against=["box", "ghost"]) | dict(parts_not_placed=["plug", "gone"], limit_mm3=500)), tmp_path)
    assert any("parts_not_placed leaves off plug:" in t for t in r["not_tested"]) and any("limit_mm3 of the file is 500" in t for t in r["not_tested"])
    assert "order: parts_not_placed names gone, which is not in manifest.json" in r["problems"] and any("'against' names ghost" in p for p in r["problems"])


@pytest.mark.parametrize("text", ["plastic washers", "vòng đệm", "two epoxied halves", "long-đen", "brass nutsert", "tắc kê nhựa", "tapped for the axle", "plastic fasteners"])
def test_more_words_for_every_other_way_to_fasten(tmp_model, text):
    assert checks.words(tmp_model(text))


def test_module_without_parts_is_not_ok(tmp_path):
    r = quick(module(tmp_path / "m", {}), tmp_path)
    assert not r["ok"] and "manifest.json lists no parts, nothing was tested" in r["problems"]


def run(*a):
    r = subprocess.run([sys.executable, "-B", "-X", "utf8", str(HERE.parent / "wb.py"), *map(str, a)], capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr


def test_command_line_never_ends_in_a_stack_trace(tmp_path):
    """Exit code 1 is the verdict NOT OK; a call that cannot work is 2 and says why."""
    m = module(tmp_path / "m", {"box": ((0, 0, 0), {})})
    calls = [("no such folder", "check", m, "--json", tmp_path / "nowhere/r.json"), ("no kinematics.json", "least", m, "--joint", "a", "--against", "b"), ("at least 1", "least", m, "--joint", "a", "--against", "b", "--step", "0")]
    for n, text in (("list", "[]"), ("rows", '{"parts": ["box"]}'), ("none", '{"parts": 3}')):
        module(tmp_path / n, {})
        (tmp_path / n / "manifest.json").write_text(text, encoding="utf-8")
        calls.append(("needs a list 'parts'", "check", tmp_path / n))
    module(tmp_path / "axis", {"box": ((0, 0, 0), {})}, kin=dict(joints={"a": dict(parent="pelvis", child="b", point=[0, 0, 0], axis=[0, 0, 0])}))
    calls.append(("has no direction", "check", tmp_path / "axis"))
    for why, *c in calls:
        code, text = run(*c)
        assert code == 2 and "Traceback" not in text and why in text, (c, text)


def test_demo_declares_its_catch_as_far_as_the_check_finds_it(tmp_path):
    """The end of the catch was looked for in steps of 1 degree: at this size it lay between two of them, and the demo failed its own check with 0.73 mm3 at 10.25 deg."""
    spec = importlib.util.spec_from_file_location("demo_build", HERE.parent / "demo/build.py")
    demo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(demo)
    size = dict(width=42.04, depth=60.0, height=22.36, wall=3.0, lid_thick=1.0, gap=0.3, finger_length=11.6, finger_width=10.0, finger_catch=1.2, cap_peg_d=3.57, cap_peg_length=4.58)
    demo.build(size, tmp_path / "demo")
    assert quick(tmp_path / "demo", tmp_path)["problems"] == []
